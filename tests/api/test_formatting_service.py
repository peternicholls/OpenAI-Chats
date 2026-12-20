"""Tests for render segment building."""

import pytest

from api.models.responses import Attachment
from api.services import formatting_service
from tests.api.conftest import build_formatted_message_content


def build_attachment(index: int) -> Attachment:
    return Attachment(
        type="image",
        url=f"/api/media/conv/file_{index}",
        filename=f"image-{index}.png",
        mime_type="image/png",
        width=640,
        height=480,
        size_bytes=1024,
        found=True,
    )


def test_build_render_segments_returns_markdown_for_plain_text() -> None:
    segments = formatting_service.build_render_segments("hello world", [])

    assert len(segments) == 1
    assert segments[0].kind == "markdown"
    assert segments[0].text == "hello world"


def test_build_render_segments_preserves_attachment_order() -> None:
    segments = formatting_service.build_render_segments(
        "Intro\n[[ATTACHMENT:0]]\nAfter",
        [build_attachment(0)],
    )

    assert [segment.kind for segment in segments] == [
        "markdown",
        "attachment",
        "markdown",
    ]
    assert segments[1].attachment_index == 0


def test_build_render_segments_creates_fallback_for_structured_payload() -> None:
    segments = formatting_service.build_render_segments(
        "Intro\n{'content_type': 'unsupported_widget', 'metadata': {'kind': 'chart'}}",
        [],
    )

    assert [segment.kind for segment in segments] == ["markdown", "fallback"]
    assert segments[1].fallback_label == "Unsupported content"


def test_build_render_segments_keeps_markdown_block_intact() -> None:
    content = build_formatted_message_content()

    segments = formatting_service.build_render_segments(content, [])

    assert len(segments) == 1
    assert segments[0].kind == "markdown"
    assert segments[0].text == content


def test_build_render_segments_leaves_code_fences_as_markdown() -> None:
    segments = formatting_service.build_render_segments(
        "```json\n{'content_type': 'unsupported_widget'}\n```",
        [],
    )

    assert len(segments) == 1
    assert segments[0].kind == "markdown"
    assert "unsupported_widget" in segments[0].text


def test_build_render_segments_preserves_prose_attachment_fallback_order() -> None:
    content = (
        "Intro paragraph before structured content.\n"
        "[[ATTACHMENT:0]]\n"
        "Follow-up prose after image.\n"
        "[[ATTACHMENT:1]]\n"
        "Trailing prose after audio.\n"
        "{'content_type': 'unsupported_widget', 'metadata': {'label': 'chart'}}"
    )

    segments = formatting_service.build_render_segments(
        content,
        [build_attachment(0), build_attachment(1)],
    )

    assert [segment.kind for segment in segments] == [
        "markdown",
        "attachment",
        "markdown",
        "attachment",
        "markdown",
        "fallback",
    ]
    assert segments[-1].fallback_label == "Unsupported content"


def test_build_render_segments_keeps_malformed_markdown_readable() -> None:
    content = "# Heading\n```python\nprint('unterminated fence')"

    segments = formatting_service.build_render_segments(content, [])

    assert len(segments) == 1
    assert segments[0].kind == "markdown"
    assert "unterminated fence" in segments[0].text


def test_build_render_segments_marks_malformed_attachment_payloads() -> None:
    content = (
        "{'content_type': 'image_asset_pointer', 'asset_pointer': 'invalid://missing'}"
    )

    segments = formatting_service.build_render_segments(content, [])

    assert len(segments) == 1
    assert segments[0].kind == "fallback"
    assert segments[0].fallback_label == "Malformed attachment payload"


def test_build_render_segments_skips_oversized_literal_eval_payloads() -> None:
    oversized = "{" + ("a" * 10_050) + "}"

    segments = formatting_service.build_render_segments(oversized, [])

    assert len(segments) == 1
    assert segments[0].kind == "markdown"
    assert segments[0].text == oversized


def test_build_render_segments_match_for_equivalent_generated_and_imported_content() -> (
    None
):
    content = build_formatted_message_content()

    generated_segments = formatting_service.build_render_segments(content, [])
    imported_segments = formatting_service.build_render_segments(content, [])

    assert [segment.model_dump() for segment in generated_segments] == [
        segment.model_dump() for segment in imported_segments
    ]


def test_build_render_segments_keep_raw_html_as_inert_markdown() -> None:
    content = "<script>alert('x')</script>\n<div>safe?</div>"

    segments = formatting_service.build_render_segments(content, [])

    assert len(segments) == 1
    assert segments[0].kind == "markdown"
    assert "<script>alert('x')</script>" in segments[0].text


def test_resolve_inline_citations_replaces_content_reference_tokens_with_markdown() -> (
    None
):
    content = "Research summary \ue200cite\ue202turn1search0\ue201"
    metadata = {
        "content_references": [
            {
                "matched_text": "\ue200cite\ue202turn1search0\ue201",
                "alt": "([Example Source](https://example.com/source))",
            }
        ]
    }

    resolved = formatting_service.resolve_inline_citations(content, metadata)

    assert resolved == "Research summary ([Example Source](https://example.com/source))"


def test_resolve_inline_citations_formats_file_citations_without_dropping_them() -> (
    None
):
    token = "\ue200cite\ue202turn1file0\ue201"
    content = f"Document summary {token}"
    start = content.index(token)
    metadata = {
        "citations": [
            {
                "start_ix": start,
                "end_ix": start + len(token),
                "metadata": {"name": "spec.pdf"},
            }
        ]
    }

    resolved = formatting_service.resolve_inline_citations(content, metadata)

    assert resolved == "Document summary (Source: spec.pdf)"


def test_resolve_inline_citations_labels_unresolved_tokens() -> None:
    content = "Unresolved \ue200cite\ue202turn9news2\ue201 token"

    resolved = formatting_service.resolve_inline_citations(content, None)

    assert resolved == "Unresolved [Reference unavailable] token"


def test_citation_and_media_normalization_preserve_literal_code() -> None:
    token = "\ue200cite\ue202turn1search0\ue201"
    text = f"Before {token}\n\n``{token}``\n\n> ~~~~text\n> {token}\n> ~~~~\n\nAfter"
    display = formatting_service.resolve_inline_citations(text, None)
    assert display == text.replace(token, "[Reference unavailable]", 1)
    pointer = "{'asset_pointer': 'sediment://file-missing'}"
    source = f"~~~text\r\n{pointer}\r\n~~~\r\n"
    assert formatting_service.media_service.resolve_message_content(
        source, "example"
    ) == (
        source,
        [],
    )


def test_cite_tag_resolves_only_matching_safe_search_entry() -> None:
    text = '<Cite refs={["turn2search3","turn2search4"]}/>'
    metadata = {
        "search_result_groups": [
            {
                "entries": [
                    {
                        "ref_id": {
                            "turn_index": 2,
                            "ref_type": "search",
                            "ref_index": 3,
                        },
                        "url": "https://example.com",
                        "title": "Example",
                    },
                    {
                        "ref_id": "turn2search4",
                        "url": "javascript:alert(1)",
                        "title": "Unsafe",
                    },
                ]
            }
        ]
    }
    assert formatting_service.resolve_inline_citations(text, metadata) == (
        "[Example](<https://example.com>) [Reference unavailable]"
    )


def test_link_expression_resolution_requires_unambiguous_source_evidence() -> None:
    ref = "turn12search0"
    expression = f"<Link url={{{ref}.url.uri}}>{{{ref}.title}}</Link>"
    literal = f"<Link url={{{ref}.url.uri}}>Report [draft] &amp;</Link>"
    title = "Report [draft] &amp;"
    result = {"title": title, "url": "https://example.com/report?a=1&b=2"}
    expected = r"[Report \[draft\] \&amp;](<https://example.com/report?a=1&amp;b=2>)"

    def render(text, *entries):
        return formatting_service.resolve_inline_citations(
            text, {"search_result_groups": [{"entries": list(entries)}]}
        )

    identified = {**result, "ref_id": ref}
    assert render(f"Before **{expression}** after.", identified) == (
        f"Before **{expected}** after."
    )
    assert render(literal, {"title": "Unrelated", "url": "https://example.org"}, result) == expected
    assert render(expression, result) == "[Reference unavailable]"
    assert render(literal, {**result, "ref_id": "turn12search1"}) == (
        r"Report \[draft\] \&amp; [Reference unavailable]"
    )
    assert render(literal, result, {**result, "url": "https://example.org"}) == (
        r"Report \[draft\] \&amp; [Reference unavailable]"
    )
    assert render(expression, identified, {**identified, "url": "https://example.org"}) == (
        "[Reference unavailable]"
    )
    for url in ("javascript:alert(1)", "file:///etc/passwd", "\x00https://example.com"):
        assert render(expression, {**identified, "url": url}) == "[Reference unavailable]"

    code_examples = (
        f"`{expression}`\n\n"
        f"~~~text\n{expression}\n~~~\n\n"
        f"<WritingBlock>\n{expression}\n</WritingBlock>\n\n"
        f"\\{expression}\n\n"
        f"{expression.replace('.title', '.title()')}"
    )
    assert render(f"{code_examples}\n\n{expression}", identified) == (
        f"{code_examples}\n\n{expected}"
    )


def test_internal_memory_marker_is_hidden_only_in_prose() -> None:
    marker = "\ue200memcite\ue201"
    literal = f"`{marker}`\n\n~~~text\n{marker}\n~~~\n\n<WritingBlock>{marker}</WritingBlock>"
    assert formatting_service.resolve_inline_citations(
        f"One sentence. {marker}\n\n{literal}\n\nAnother {marker} sentence.", None
    ) == f"One sentence.\n\n{literal}\n\nAnother sentence."


def test_transcript_charts_and_inert_blocks_from_synthetic_fixtures() -> None:
    import json
    from pathlib import Path

    fixture_path = (
        Path(__file__).parents[2]
        / "specs/004-frontend-formatting/formatting-fixtures.json"
    )
    cases = json.loads(fixture_path.read_text())["cases"]
    for case in (case for case in cases if "segments" in case):
        text = case["text"]
        if repeat := case.get("repeat"):
            value = repeat["find"]
            separator = repeat.get("separator", "")
            text = (
                text.replace(value, separator.join([value] * repeat["count"]), 1)
                if separator
                else text.replace(value, "x" * repeat["count"], 1)
            )
        segments = formatting_service.build_render_segments(
            text, [build_attachment(i) for i in range(case.get("attachments", 0))]
        )
        assert [segment.kind for segment in segments] == case["segments"], case["id"]
        if "chart" in case:
            assert (
                segments[0].chart.model_dump(exclude_none=True, by_alias=True)
                == case["chart"]
            )
        if case["id"] == "app-inert":
            assert "<script>noop()</script>" in segments[1].text
            assert segments[2].text == "After"


def test_unknown_layout_tags_with_supported_prefix_are_inert() -> None:
    content = "<grid-item>Unknown grid item</grid-item>\n\nLater"
    segments = formatting_service.build_render_segments(content, [])
    assert segments[0].kind == "markdown"
    assert segments[0].text == content


def test_adjacent_chart_labels_and_single_line_app_preserve_block_order() -> None:
    chart = (
        '<Chart content={{"chartType":"bar","xKey":"label",'
        '"series":[{"dataKey":"value"}],"data":[{"label":"one `","value":1}]}}/>'
    )
    source = (
        f'{chart}\n{chart}\n<AppBlock title="Demo"><p>Example</p></AppBlock>\nLater'
    )
    segments = formatting_service.build_render_segments(source, [])
    assert [segment.kind for segment in segments] == [
        "chart",
        "chart",
        "fallback",
        "markdown",
    ]
    assert segments[-1].text == "Later"


def test_nested_diagram_layout_and_static_figure():
    source = (
        "Before\n\n<card gap={1}>\n"
        '<box border radius="lg" padding={3} align="center">\n'
        '  **First layer**\n  <text size="sm">Layer detail</text>\n</box>\n'
        '<box align="center"><icon name="arrow-down" color="secondary"/></box>\n'
        '<box><text size="sm" weight="medium">Second layer</text>\n'
        '<svg viewBox="0 0 20 20" width="100%"><path d="M0 1 H15" stroke="#123456"/>'
        '<text x="1" y="8">Sample</text></svg>\n</box>\n'
        "<caption>Diagram caption</caption>\n</card>\n\nAfter"
    )
    prose, figure, tail = formatting_service.build_render_segments(source, [])
    assert prose.text == "Before" and tail.text == "After"
    assert figure.kind == "layout"
    first, connector, second, caption = figure.node.children
    assert first.children[0].text == "**First layer**"
    assert first.children[1].children[0].text == "Layer detail"
    assert connector.children[0].icon == "arrow-down"
    assert second.children[1].description == "Static diagram showing Sample"
    assert caption.children[0].text == "Diagram caption"


@pytest.mark.parametrize(
    "markup",
    [
        '<svg viewBox="0 0 20 20"><line x1={value}/></svg>',
        '<svg viewBox="0 0 20 20"><image href="https://example.com/a.png"/></svg>',
        '<svg viewBox="0 0 20 20"><path d="M0 0" onload="noop()"/></svg>',
        '<svg viewBox="0 0 20 20"><path d="M0 0" fill="url(https://example.com/a)"/></svg>',
    ],
)
def test_unsupported_figure_is_inert(markup):
    segments = formatting_service.build_render_segments(markup + "\n\nAfter", [])
    assert [segment.kind for segment in segments] == ["fallback", "markdown"]
    assert segments[0].text == markup
    assert segments[1].text == "After"
    code = "~~~xml\n" + markup + "\n~~~"
    assert formatting_service.build_render_segments(code, [])[0].text == code


def test_repeated_rows_grid_and_attachment_order():
    source = (
        "Intro\n<grid columns={2}><grid-item><card>"
        '{#each [{n:"Alpha",i:"layers"},{n:"Beta",i:"users"}] as step,j}'
        "<row><icon name={step.i}/><caption>{step.n}</caption></row>"
        '{#if j<1}<icon name="arrow-down"/>{/if}{/each}'
        "</card></grid-item></grid>\n[[ATTACHMENT:0]]\nEnd"
    )
    intro, grid, attachment, end = formatting_service.build_render_segments(
        source, [build_attachment(0)]
    )
    assert (intro.text, grid.kind, attachment.attachment_index, end.text) == (
        "Intro",
        "layout",
        0,
        "End",
    )
    first, arrow, last = grid.node.children[0].children[0].children
    assert first.children[1].children[0].text == "Alpha"
    assert arrow.icon == "arrow-down"
    assert last.children[0].icon == "users"


def test_geometry_local_arrows_and_numeric_expansion():
    from base64 import b64decode

    source = (
        '<svg viewBox="0 0 120 80"><defs><marker id="end" orient="auto">'
        '<path d="M0 0 L2 2 L0 4"/></marker></defs>'
        '<g markerEnd="url(#end)"><path d="M1 2 L50 2"/></g>'
        '<ellipse rx="15" ry="10" cx="45" cy="30"/>'
        '<text transform="rotate(-90 12 45)" fill="currentColor">Axis</text>'
        "{#each Array.from({length:4},(_,i)=>i) as i}"
        '<rect x={i%2} y={Math.floor(i/2)} fill={i<2?"#abc":"#def"}/>{/each}</svg>'
    )
    (segment,) = formatting_service.build_render_segments(source, [])
    light, dark = [
        b64decode(url.split(",")[1]).decode()
        for url in (segment.image_url, segment.dark_image_url)
    ]
    assert 'marker-end="url(#end)"' in light and "rotate(-90 12 45)" in light
    assert light.count("<rect") == 4 and light.count("#abc") == 2
    assert "#cbd5e1" in dark and "#334155" in light
    assert "Axis" in segment.description and segment.source == source


@pytest.mark.parametrize(
    "body",
    [
        '<path markerEnd="url(#missing)"/>',
        '<path markerEnd="url(https://example.org/x)"/>',
        '<text transform="scale(foo)">No</text>',
        "{#each Array.from({length:129},(_,i)=>i) as i}<circle cx={i}/>{/each}",
        "{#each [1] as i}<circle cx={eval(i)}/>{/each}",
    ],
)
def test_rejected_nested_figure_preserves_source(body):
    svg = '<svg viewBox="0 0 10 10">' + body + "</svg>"
    (layout,) = formatting_service.build_render_segments("<card>" + svg + "</card>", [])
    assert layout.node.children[0].kind == "unavailable"
    assert layout.node.children[0].source == svg


@pytest.mark.parametrize(
    "body",
    [
        "<box>Bad</row>",
        "<box>" * 15 + "Deep" + "</box>" * 15,
        "{#each fetch() as x}<caption>{x}</caption>{/each}",
        '<box onclick="go()">Content</box>',
    ],
)
def test_rejected_layout_preserves_source_and_prose(body):
    source = "<card>" + body + "</card>"
    fallback, tail = formatting_service.build_render_segments(source + "\nTail", [])
    assert fallback.kind == "fallback" and fallback.text == source
    assert tail.text == "Tail"


def test_interactive_state_and_control_are_one_inert_disclosure():
    source = "{@body const n=state(1)}\n<card><slider value={n}/></card>"
    start, widget, end = formatting_service.build_render_segments(
        "Start\n" + source + "\nEnd", []
    )
    assert (start.text, widget.kind, widget.text, end.text) == (
        "Start",
        "fallback",
        source,
        "End",
    )
    assert widget.fallback_label == "Unsupported interactive controls"


def test_sine_samples_and_channel_labels():
    import base64

    svg = (
        '<svg viewBox="0 0 100 40">'
        "{#each Array.from({length:3},(_,i)=>({x:i*10,y:10+Math.sin(i*Math.PI/2)})) as p}"
        '<circle cx={p.x} cy={p.y} r="1"/>{/each}'
        '{#each [0,1] as bit,i}<text x={i*12} y="30" '
        'fill={bit===1?"#abc":"currentColor"}>{bit}</text>{/each}</svg>'
    )
    (segment,) = formatting_service.build_render_segments(svg, [])
    data = base64.b64decode(segment.image_url.split(",")[1]).decode()
    assert 'cx="10" cy="11"' in data and data.count("<circle") == 3
    assert segment.description.endswith("0, 1")


def test_spacing_variants_leave_original_svg_and_unrelated_geometry_intact():
    from base64 import b64decode
    from xml.etree import ElementTree

    def render(svg):
        (layout,) = formatting_service.build_render_segments(f"<card>{svg}</card>", [])
        image = layout.node.children[0]
        assert image.source == svg
        return image

    def read(url):
        return ElementTree.fromstring(b64decode(url.split(",")[1]))

    venn = (
        '<svg viewBox="0 0 340 228">'
        + "".join(
            f'<circle cx="{x}" cy="{y}" r="73"/>'
            for x, y in [(115, 86), (225, 86), (170, 151)]
        )
        + '<g fill="currentColor">'
        + "".join(
            f'<text x="{x}" y="{y}">Item</text>'
            for x, y in [
                (103, 70),
                (103, 85),
                (237, 70),
                (237, 85),
                (170, 181),
                (170, 112),
                (170, 126),
            ]
        )
        + "</g></svg>"
    )
    image = render(venn)
    assert read(image.image_url)[0].get("cx") == "115"
    for url in [image.spaced_url, image.dark_spaced_url]:
        assert read(url)[0].get("cx") == "134"
        assert read(url)[-1][-1].get("y") == "112"
    assert render(venn.replace('r="73"', 'r="60"')).spaced_url is None

    nested = (
        '<svg viewBox="0 0 340 260">'
        + "".join(
            f'<ellipse cx="170" cy="{y}" rx="{rx}" ry="{ry}"/>'
            for y, rx, ry in [
                (133, 163, 122),
                (146, 130, 94),
                (158, 95, 68),
                (171, 53, 40),
            ]
        )
        + "<g>"
        + "".join(f'<text x="170" y="{y}">Layer</text>' for y in [36, 75, 113, 175])
        + "</g></svg>"
    )
    rings = render(nested.replace(">Layer<", ">Long example label<"))
    assert read(rings.image_url)[0].tag.endswith("ellipse")
    assert "Long example label" in rings.description
    for url in [rings.spaced_url, rings.dark_spaced_url]:
        svg = read(url)
        assert svg.get("viewBox") == "0 0 340 340"
        assert [e.get("r") for e in svg[:-1]] == ["162", "123", "84", "41"]
        assert all(
            e.tag.endswith("circle") and e.get("cx") == e.get("cy") == "170"
            for e in svg[:-1]
        )
        assert " ".join(svg[-1][2].itertext()) == "Long example label"

    loop = (
        (
            '<svg viewBox="0 0 340 270"><defs><marker id="tip"><path d="M0 0 L2 2"/></marker></defs>'
            '<g markerEnd="url(#tip)">'
        )
        + "".join(
            f'<path d="{path}"/>'
            for path in [
                "M210 44 Q275 44 275 104",
                "M275 155 Q275 218 210 218",
                "M130 218 Q65 218 65 155",
                "M65 104 Q65 44 130 44",
            ]
        )
        + "</g><g>"
        + "".join(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}"/>'
            for x, y, w, h in [
                (105, 18, 130, 46),
                (215, 106, 120, 48),
                (105, 196, 130, 46),
                (5, 106, 120, 48),
            ]
        )
        + "</g></svg>"
    )
    arrows = read(render(loop).spaced_url)[1]
    assert arrows.get("marker-end") == "url(#tip)"
    assert arrows[1].get("d").endswith("237 219")
    assert arrows[3].get("d").endswith("103 41")


def test_local_locations_preserve_order_and_reject_missing_addresses():
    source = (
        '<MapWidgetV3 title="Sites" points={[{"name":"A","address":"North"},'
        '{"name":"B","address":"South"}]}/>'
    )
    before, locations, after = formatting_service.build_render_segments(
        "Before\n" + source + "\nAfter", []
    )
    assert (before.text, locations.kind, after.text) == ("Before", "locations", "After")
    assert locations.source == source and [p.name for p in locations.points] == [
        "A",
        "B",
    ]
    bad = source.replace('"North"', "null")
    (fallback,) = formatting_service.build_render_segments(bad, [])
    assert fallback.kind == "fallback" and fallback.text == bad


def test_linear_slider_declaration_is_data_only():
    source = (
        "{@body const [coverage,setCoverage]=DIL.useState(25)}\n"
        "{@body const outcomes=100+4*coverage}\n"
        "<card gap={4}><title>Trial</title><caption>Example</caption>"
        "<title tabularNums={true}>{coverage}%</title>"
        "<slider min={0} max={100} step={5} value={coverage} onChange={setCoverage} "
        'marks={[{value:0,label:"0%"},{value:50,label:"50%"},{value:100,label:"100%"}]}/>'
        "<grid columns={2}><caption>Group</caption><title tabularNums={true}>{coverage*10}</title>"
        "<caption>Count</caption><title tabularNums={true}>{outcomes}</title></grid>"
        '<svg viewBox="0 0 320 113"><rect width={outcomes*.3}/>'
        "<text x={17+outcomes*.3}>{outcomes}</text></svg>"
        "<box padding={3}><caption>Change</caption><title>+{outcomes-100}</title></box>"
        "<caption>Illustration</caption></card>"
    )
    (model,) = formatting_service.build_render_segments(source, [])
    assert (model.kind, model.initial, model.baseline, model.gain) == (
        "scenario",
        25,
        100,
        4,
    )
    for invalid in [
        source.replace("100+4", "100+20"),
        source.replace("step={5}", "step={0}"),
        source.replace("onChange={setCoverage}", "onChange={run()}"),
        source.replace("coverage*10", "fetch()"),
    ]:
        (rejected,) = formatting_service.build_render_segments(invalid, [])
        assert rejected.kind == "fallback" and rejected.text == invalid


def test_indexed_svg_rows_support_colours_labels_and_safe_arithmetic():
    from base64 import b64decode
    from xml.etree import ElementTree

    svg = (
        '<svg viewBox="0 0 150 120"><g fill="none"><path d="M25 40 L100 40"/></g>'
        '{#each [[25,40,"Ink & paper","#357"],[100,40,"Print","#765"]] as n}'
        '<circle cx={n[0]} cy={n[1]} r="18" fill={n[3]} stroke={n[3]}/>'
        '<text x={n[0]} y={n[1]+3} textAnchor="middle">{n[2]}</text>{/each}</svg>'
    )
    (figure,) = formatting_service.build_render_segments(svg, [])
    assert figure.source == svg and "Ink & paper" in figure.description
    rendered = ElementTree.fromstring(b64decode(figure.spaced_url.split(",")[1]))
    assert rendered[0][0].get("d") == "M43.000 40.000 L82.000 40.000"
    assert rendered[1].get("fill") == "#357"
    assert rendered[2].get("y") == "43"


@pytest.mark.parametrize(
    "bad", ["p[2]", "p[-1]", "p[0:1]", "p[run()]", "p[1].x", "p[1][0]"]
)
def test_indexed_svg_rejects_unknown_columns_and_expressions(bad):
    source = (
        '<svg viewBox="0 0 10 10">{#each [[1,2]] as p}<circle cx={'
        + bad
        + "}/>{/each}</svg>"
    )
    (fallback,) = formatting_service.build_render_segments(source, [])
    assert fallback.kind == "fallback" and fallback.text == source


def test_indexed_svg_path_and_text_use_only_supported_values():
    source = (
        '<svg viewBox="0 0 120 80">{#each [[10,12],[30,33]] as p}'
        "<path d={`M5 5 L${p[0]} ${p[1]}`}/>{/each}</svg>"
    )
    assert formatting_service.build_render_segments(source, [])[0].kind == "figure"
    for altered in (
        source.replace("p[0]", "fetch()"),
        source.replace("[10,12]", '["<script>",12]'),
    ):
        assert (
            formatting_service.build_render_segments(altered, [])[0].kind == "fallback"
        )


def test_bounded_diagram_labels_and_local_shape_references():
    import base64

    svg = (
        '<svg viewBox="0 0 200 200"><defs>'
        '<clipPath id="window"><rect width="200" height="200"/></clipPath>'
        '<marker id="tip"><path d="M0 0 L5 4 L0 8"/></marker></defs>'
        '<g clipPath="url(#window)">{#each [[5,20],[25,50]] as p,i}'
        '<line x1={p[0]} y2={p[1]} markerEnd={(p[1]===50||p[1]===70)?"url(#tip)":undefined}/>'
        "<text x={i===0?10:20}>{String.fromCharCode(65+i)}</text>"
        "<text>{[31,46][i]}</text>{/each}</g>"
        '{#each [{t:["One","Two"],ok:true}] as item}'
        '<text fill={item.ok?"#435":"#265"}>{item.t[1]}</text>{/each}</svg>'
    )
    (figure,) = formatting_service.build_render_segments(svg, [])
    assert figure.description.endswith("A, 31, B, 46, Two")
    xml = base64.b64decode(figure.image_url.split(",")[1]).decode()
    assert xml.count('marker-end="url(#tip)"') == 1
    for bad in [
        svg.replace("#tip", "https://example.org/icon"),
        svg.replace("#window", "#tip"),
        svg.replace("65+i", "run()"),
        svg.replace("item.t[1]", "item.t[7]"),
    ]:
        assert formatting_service.build_render_segments(bad, [])[0].kind == "fallback"


def test_theme_overrides_and_conditional_layer_layout():
    source = (
        '<box border radius="xl" gap={1} align="center">'
        '{#each [{a:"Source",b:"value = 12"},{a:"Target",b:"item #$24; ready"}] as item,i}'
        '<box width="100%" background={i===1?"surface-secondary":"surface"}>'
        "<text>{item.a}</text><caption>{item.b}</caption></box>"
        '{#if i!==1}<icon name="arrow-down"/>{/if}{/each}'
        '<divider color="strong"/>'
        '<box theme="light" background="#eaeaff" border={{size:2,color:"#446699"}}>'
        '<row justify="between"><icon name="cpu"/><text color="#456789">Detail</text></row></box>'
        "</box>"
    )
    (layout,) = formatting_service.build_render_segments(source, [])
    first, arrow, second, divider, detail = layout.node.children
    assert first.background == "surface" and second.background == "surface-secondary"
    assert second.children[1].children[0].text == "item #$24; ready"
    assert arrow.icon == "arrow-down" and divider.color == "strong"
    assert (detail.theme, detail.border_width, detail.border_color) == (
        "light",
        2,
        "#446699",
    )
    assert detail.children[0].justify == "between"
    assert detail.children[0].children[1].color == "#456789"
    for invalid in [
        source.replace("i!==1", "alert(1)"),
        source.replace('theme="light"', 'theme="custom"'),
        source.replace("#446699", "url(https://example.com)"),
    ]:
        (fallback,) = formatting_service.build_render_segments(invalid, [])
        assert fallback.kind == "fallback" and fallback.text == invalid


def test_unsaved_image_request_only_affects_its_own_position():
    (layout,) = formatting_service.build_render_segments(
        '<box>Before<AsyncImage query="Synthetic circuit" aspectRatio="4:3"/>After</box>',
        [],
    )
    before, request, after = layout.node.children
    assert (before.text, request.kind, after.text) == (
        "Before",
        "image-request",
        "After",
    )
    assert request.description == "Synthetic circuit" and request.image_url is None


def test_inline_badges_keep_markdown_context_but_cards_stay_structured():
    source = (
        '<badge color="success">Ready</badge> **Report**\n'
        '- <badge>Review</badge> Item\n\n'
        '<card><row><badge color="info">New</badge></row></card>'
    )
    prose, layout = formatting_service.build_render_segments(source, [])
    assert prose.kind == "markdown" and prose.text == source.split("\n\n")[0]
    assert layout.node.children[0].children[0].kind == "badge"
