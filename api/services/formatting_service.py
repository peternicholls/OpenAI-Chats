"""Helpers for building ordered render segments from message content."""

import ast
import json
import re
from collections.abc import Callable, Iterator
from html import escape
from typing import Any
from urllib.parse import urlsplit

from api.models.chart import parse_chart
from api.models.interactive import (
    parse_checklist,
    parse_locations,
    parse_scenario,
    parse_usage_filter,
)
from api.models.responses import (
    Attachment,
    AttachmentSegment,
    ChartSegment,
    Citation,
    FallbackSegment,
    FigureSegment,
    GallerySegment,
    LayoutSegment,
    MarkdownSegment,
    MediaPart,
    RenderSegment,
    TextPart,
    TypedPart,
    UnknownPart,
    WritingSegment,
)
from api.services import media_service
from chatgpt_archive.figure_layout import layout_blocks, parse_figure_layout
from chatgpt_archive.gallery import parse_gallery
from chatgpt_archive.markdown_source import code_spans
from chatgpt_archive.media import asset_metadata_id
from chatgpt_archive.static_figure import SVG_BLOCK, static_figure
from chatgpt_archive.transcript_markup import literal_blocks, writing_content

CITE_TAG = re.compile(
    r'<Cite\s+(?:ref="([^"<>]{1,80})"'
    r'|refs=(?:"([^"<>]{1,80})"|\{(\[[^\r\n<>]{1,800}\])\}))\s*/>'
)
CITE_IDENTIFIER = re.compile(r"turn\d+(?:search|view|file|news)\d+")
LINK_TAG = re.compile(
    r"(?<!\\)<Link url=\{(?P<ref>turn[0-9]{1,20}search[0-9]{1,20})\.url\.uri\}>"
    r"(?P<label>[^<>{}\r\n\uE200]{1,500}|\{(?P=ref)\.title\})</Link>"
)
UNAVAILABLE = "[Reference unavailable]"
SAFE_ALT = re.compile(r"(\()?\[([^\[\]\r\n]{1,200})\]\((https?://[^\s()<>]+)\)(\))?")
CITATION_TOKEN_RE = re.compile(
    r"\uE200(?:file)?cite(?:\uE202turn\d+(?:search|view|file|news)\d+)+\uE201"
)
MEMORY_MARKER = re.compile(r"(?:(?<=\S) )?\uE200memcite\uE201")
STRUCTURED_KEYS = {
    "asset_pointer",
    "content_type",
    "metadata",
    "mime_type",
    "attachments",
}
MAX_STRUCTURED_PAYLOAD_LENGTH = 10_000


def resolve_inline_citations(content: str | None, metadata: dict[str, Any] | None) -> str | None:
    """Resolve archived citations and link expressions in prose."""
    if not content:
        return content

    protected = sorted(
        [*code_spans(content), *((block.start, block.end) for block in literal_blocks(content))]
    )

    def in_prose(start: int, end: int) -> bool:
        return not any(start < right and end > left for left, right in protected)

    replacements = [
        (start, end, label)
        for start, end, label in _collect_file_citation_replacements(content, metadata)
        if in_prose(start, end) and CITATION_TOKEN_RE.fullmatch(content[start:end])
    ]
    replacements.extend(
        (*match.span(), "") for match in MEMORY_MARKER.finditer(content) if in_prose(*match.span())
    )
    raw_references = (metadata or {}).get("content_references")
    references = (
        {
            reference["matched_text"]: reference
            for reference in raw_references
            if isinstance(reference, dict) and isinstance(reference.get("matched_text"), str)
        }
        if isinstance(raw_references, list)
        else {}
    )
    occupied = {(start, end) for start, end, _ in replacements}
    for match in LINK_TAG.finditer(content):
        if not in_prose(*match.span()):
            continue
        label = match["label"]
        if label.startswith("{"):
            label = None
        replacements.append(
            (*match.span(), _lookup_search_result(match["ref"], metadata, title=label))
        )
    for match in CITATION_TOKEN_RE.finditer(content):
        if in_prose(*match.span()) and match.span() not in occupied:
            reference = references.get(match[0], {})
            alt = reference.get("alt")
            parsed_alt = SAFE_ALT.fullmatch(alt) if isinstance(alt, str) else None
            if parsed_alt and _safe_http_url(parsed_alt[3]):
                label = alt
            else:
                label = _source_link(reference.get("title"), reference.get("url"))
            replacements.append((*match.span(), label))
    for match in CITE_TAG.finditer(content):
        if not in_prose(*match.span()):
            continue
        identifiers = [match[1] or match[2]]
        if match[3]:
            try:
                identifiers = json.loads(match[3])
            except (ValueError, RecursionError):
                continue
            if not all(
                isinstance(ref, str) and CITE_IDENTIFIER.fullmatch(ref) for ref in identifiers
            ):
                continue
        links = [_lookup_search_result(identifier, metadata) for identifier in identifiers]
        replacements.append((*match.span(), " ".join(links) or UNAVAILABLE))
    return _apply_replacements(content, replacements)


def _safe_http_url(url: str) -> bool:
    if re.search(r"[\x00-\x20\x7f\s\\<>()]", url):
        return False
    try:
        parsed = urlsplit(url)
        return parsed.scheme in {"http", "https"} and bool(parsed.hostname)
    except ValueError:
        return False


def _source_link(label: Any, url: Any) -> str:
    if not isinstance(url, str) or not _safe_http_url(url):
        return UNAVAILABLE
    safe_label = _plain_label(label)
    return f"[{safe_label}](<{escape(url, quote=False)}>)"


def _plain_label(label: Any) -> str:
    if not isinstance(label, str):
        return "Source"
    normalized = " ".join(label.split())[:500]
    return re.sub(r"([\\`*_[\]<>&~])", r"\\\1", normalized) or "Source"


def _search_entries(metadata: dict[str, Any] | None) -> Iterator[dict[str, Any]]:
    groups = (metadata or {}).get("search_result_groups")
    if isinstance(groups, list):
        for group in groups:
            if not isinstance(group, dict) or not isinstance(group.get("entries"), list):
                continue
            for entry in group["entries"]:
                if isinstance(entry, dict):
                    yield entry


def _lookup_search_result(
    identifier: str, metadata: dict[str, Any] | None, *, title: str | None = None
) -> str:
    explicit = []
    title_matches = []
    for entry in _search_entries(metadata):
        ref_id = entry.get("ref_id")
        if isinstance(ref_id, dict):
            ref_id = (
                f"turn{ref_id.get('turn_index')}{ref_id.get('ref_type')}{ref_id.get('ref_index')}"
            )
        if ref_id == identifier:
            explicit.append(entry)
        elif ref_id is None and title and entry.get("title") == title:
            title_matches.append(entry)
    candidates = explicit or title_matches
    if len(candidates) == 1:
        entry = candidates[0]
        link = _source_link(title or entry.get("title"), entry.get("url"))
        if link != UNAVAILABLE:
            return link
    return f"{_plain_label(title)} {UNAVAILABLE}" if title else UNAVAILABLE


def build_render_segments(
    content: str | None, attachments: list[Attachment]
) -> list[RenderSegment]:
    """Convert saved source into ordered transcript segments."""
    segments: list[RenderSegment] = []
    rendered_indexes: set[int] = set()
    if content:
        previous = 0
        cards = (
            iter(layout_blocks(content, list(code_spans(content))))
            if "<Chart" in content and "<card" in content
            else iter(())
        )
        card = next(cards, None)
        for block in literal_blocks(content):
            while card and card[1] <= block.start:
                card = next(cards, None)
            if (
                block.kind == "chart"
                and card
                and card[0] < block.start
                and block.end < card[1]
                and content.startswith("<card", card[0])
                and content[card[0] : card[1]].endswith("</card>")
            ):
                continue
            _append_prose(
                content[previous : block.start], segments, rendered_indexes, len(attachments)
            )
            chart = parse_chart(block.text.strip()) if block.kind == "chart" else None
            draft = writing_content(block.text) if block.kind == "writing" else None
            gallery = parse_gallery(block.text) if block.kind == "app" else None
            if gallery is not None:
                segments.append(GallerySegment(gallery=gallery, source=block.text))
            elif draft is not None:
                segments.append(WritingSegment(text=draft))
            elif chart is not None:
                segments.append(ChartSegment(kind="chart", chart=chart))
            else:
                label = (
                    "Unsupported application block"
                    if block.kind == "app"
                    else "Unsupported chart declaration"
                )
                segments.append(
                    FallbackSegment(kind="fallback", text=block.text, fallback_label=label)
                )
            previous = block.end
        _append_prose(content[previous:], segments, rendered_indexes, len(attachments))
    segments.extend(
        AttachmentSegment(kind="attachment", attachment_index=index)
        for index in range(len(attachments))
        if index not in rendered_indexes
    )
    return segments


def _append_prose(
    text: str, segments: list[RenderSegment], rendered_indexes: set[int], attachment_count: int
) -> None:
    markdown: list[str] = []
    offset = 0
    spans = iter(code_spans(text))
    code = next(spans, None)
    for line in text.splitlines(keepends=True):
        end = offset + len(line)
        while code and code[1] <= offset:
            code = next(spans, None)
        if code and code[0] < end:
            markdown.append(line)
            offset = end
            continue
        offset = end
        token = media_service.ATTACHMENT_TOKEN_RE.fullmatch(line.strip())
        if token:
            index = int(token[1])
            if index < attachment_count and index not in rendered_indexes:
                _flush_markdown_segment(markdown, segments)
                segments.append(AttachmentSegment(kind="attachment", attachment_index=index))
                rendered_indexes.add(index)
                continue
        fallback = classify_structured_payload(line)
        if fallback:
            _flush_markdown_segment(markdown, segments)
            segments.append(fallback)
        else:
            markdown.append(line)
    _flush_markdown_segment(markdown, segments)


def classify_structured_payload(raw_text: str) -> FallbackSegment | None:
    """Return a fallback segment when a line contains structured transport payload data."""
    stripped = raw_text.strip()
    if not stripped:
        return None

    if not _looks_like_structured_payload(stripped):
        return None

    parsed = _parse_payload(stripped)
    if parsed is None:
        if _mentions_structured_keys(stripped):
            return FallbackSegment(
                kind="fallback",
                text=stripped,
                fallback_label="Malformed content",
            )
        return None

    if not _contains_structured_keys(parsed):
        return None

    fallback_label = "Unsupported content"
    if _contains_asset_pointer(parsed):
        fallback_label = "Malformed attachment payload"

    return FallbackSegment(kind="fallback", text=stripped, fallback_label=fallback_label)


def _flush_markdown_segment(markdown_lines: list[str], segments: list[RenderSegment]) -> None:
    if not markdown_lines:
        return

    text = "".join(markdown_lines).strip("\r\n")
    markdown_lines.clear()
    if not text.strip():
        return

    protected = list(code_spans(text))
    cursor = 0
    for start, end in layout_blocks(text, protected):
        # State declarations immediately preceding a widget belong to its source.
        bindings = re.search(r"(?m)^(?:\{@body [^\n]{1,1024}\}\r?\n){1,8}\Z", text[cursor:start])
        if bindings and not any(a <= cursor + bindings.start() < b for a, b in protected):
            start = cursor + bindings.start()
        source = text[start:end]
        _append_figures(text[cursor:start], segments)
        widget = parse_scenario(source) or parse_checklist(source) or parse_usage_filter(source)
        if widget:
            segments.append(widget)
            cursor = end
            continue
        layout = _layout_with_charts(source) if "<Chart" in source else parse_figure_layout(source)
        if layout:
            segments.append(LayoutSegment(node=layout))
        else:
            segments.append(
                FallbackSegment(
                    kind="fallback",
                    text=source,
                    fallback_label=(
                        "Unsupported interactive controls"
                        if "{@body" in source
                        else "Unsupported layout or expression"
                    ),
                )
            )
        cursor = end
    _append_figures(text[cursor:], segments)


def _layout_with_charts(source: str) -> dict | None:
    """Keep validated native charts at their positions inside a card."""
    if (
        len(source) > 60_000
        or "<chart-ref" in source.lower()
        or "{#each" in source
        and "<Chart" in source[source.index("{#each") : source.rfind("{/each}")]
    ):
        return None
    charts = []
    parts = []
    offset = 0
    for block in literal_blocks(source):
        if block.kind != "chart" or len(charts) >= 8:
            return None
        chart = parse_chart(block.text.strip())
        if chart is None:
            return None
        parts.extend([source[offset : block.start], f'<chart-ref index="{len(charts)}"/>'])
        charts.append(chart)
        offset = block.end
    parts.append(source[offset:])
    return parse_figure_layout("".join(parts), charts=charts)


def _append_figures(text: str, segments: list[RenderSegment]) -> None:
    cursor = 0
    protected = list(code_spans(text))
    for match in re.finditer(
        r'(?m)^(?:<DisplayAutomation automation_id="[\w-]{1,80}"\s*/>|'
        r"<(?:Graph|MapWidgetV3) [^\n]+?/>|\{@body [^\n]+?\})[ \t]*$|"
        + "(?s:"
        + SVG_BLOCK.pattern
        + ")",
        text,
    ):
        # A template literal inside SVG path data is part of the figure, not
        # a Markdown code span. Still protect fenced and inline examples.
        if any(
            start < match.end()
            and end > match.start()
            and not (
                match.start() < start < end < match.end()
                and text[start - 3 : start] == "d={"
                and text[end] == "}"
            )
            for start, end in protected
        ):
            continue
        before = text[cursor : match.start()].strip("\r\n")
        if before.strip():
            segments.append(MarkdownSegment(kind="markdown", text=before))
        if match[0].startswith("<DisplayAutomation "):
            segments.append(LayoutSegment(node={"kind": "automation", "source": match[0]}))
            cursor = match.end()
            continue
        locations = parse_locations(match[0])
        if locations:
            segments.append(locations)
            cursor = match.end()
            continue
        figure = static_figure(match[0])
        if figure:
            dark = static_figure(match[0], "#cbd5e1")
            segments.append(
                FigureSegment(
                    kind="figure",
                    image_url=figure.url,
                    description=figure.description,
                    spaced_url=figure.spaced_url,
                    dark_spaced_url=dark.spaced_url if dark else None,
                    dark_image_url=dark.url if dark else None,
                    source=match[0],
                )
            )
        else:
            segments.append(
                FallbackSegment(
                    kind="fallback",
                    text=match[0],
                    fallback_label="Unsupported SVG geometry or expression"
                    if match[0].startswith("<svg")
                    else "Unsupported interactive map"
                    if match[0].startswith("<MapWidgetV3")
                    else "Unsupported interactive declaration",
                )
            )
        cursor = match.end()
    tail = text[cursor:].strip("\r\n")
    if tail.strip():
        segments.append(MarkdownSegment(kind="markdown", text=tail))


def _looks_like_structured_payload(text: str) -> bool:
    return (text.startswith("{") and text.endswith("}")) or (
        text.startswith("[") and text.endswith("]")
    )


def _parse_payload(text: str) -> Any | None:
    if len(text) > MAX_STRUCTURED_PAYLOAD_LENGTH:
        return None
    try:
        return ast.literal_eval(text)
    except (SyntaxError, ValueError):
        return None


def _mentions_structured_keys(text: str) -> bool:
    lowered = text.lower()
    return any(key in lowered for key in STRUCTURED_KEYS)


def _contains_structured_keys(value: Any) -> bool:
    if isinstance(value, dict):
        if STRUCTURED_KEYS.intersection(value):
            return True
        return any(_contains_structured_keys(item) for item in value.values())
    if isinstance(value, list):
        return any(_contains_structured_keys(item) for item in value)
    return False


def _contains_asset_pointer(value: Any) -> bool:
    if isinstance(value, dict):
        if "asset_pointer" in value:
            return True
        return any(_contains_asset_pointer(item) for item in value.values())
    if isinstance(value, list):
        return any(_contains_asset_pointer(item) for item in value)
    return False


def _collect_file_citation_replacements(
    content: str, metadata: dict[str, Any] | None
) -> list[tuple[int, int, str]]:
    if not metadata:
        return []

    citations = metadata.get("citations")
    if not isinstance(citations, list):
        return []

    replacements: list[tuple[int, int, str]] = []
    for citation in citations:
        if not isinstance(citation, dict):
            continue
        start = citation.get("start_ix")
        end = citation.get("end_ix")
        if not isinstance(start, int) or not isinstance(end, int):
            continue
        if start < 0 or end <= start or end > len(content):
            continue

        replacement = _format_file_citation(citation)
        if replacement is None:
            continue

        replacements.append((start, end, replacement))

    return replacements


def _format_file_citation(citation: dict[str, Any]) -> str | None:
    metadata = citation.get("metadata")
    if not isinstance(metadata, dict):
        return None

    raw_label = metadata.get("title") or metadata.get("name") or "Source"
    if not isinstance(raw_label, str):
        raw_label = "Source"

    label = " ".join(raw_label.split()).strip()
    if not label:
        label = "Source"

    if _safe_http_url(str(metadata.get("url", ""))):
        return _source_link(label, metadata["url"])
    return f"(Source: {_plain_label(label)})"


def _apply_replacements(content: str, replacements: list[tuple[int, int, str]]) -> str:
    if not replacements:
        return content

    resolved = content
    applied_spans: list[tuple[int, int]] = []
    for start, end, replacement in sorted(replacements, key=lambda item: item[0], reverse=True):
        if any(
            start < existing_end and end > existing_start
            for existing_start, existing_end in applied_spans
        ):
            continue
        resolved = resolved[:start] + replacement + resolved[end:]
        applied_spans.append((start, end))

    return resolved


def build_source_citations(
    metadata: dict[str, Any],
    resolve_attachment: Callable[[str, dict[str, Any]], Attachment] | None,
) -> list[Citation]:
    """Classify references in source order and expose only validated destinations."""
    citations = []
    for key in ("content_references", "citations"):
        entries = metadata.get(key)
        if not isinstance(entries, list):
            continue
        for entry in entries:
            if not isinstance(entry, dict):
                continue
            detail = entry.get("metadata")
            fields = {**(detail if isinstance(detail, dict) else {}), **entry}
            source_type = fields.get("type")
            if not isinstance(source_type, str):
                source_type = "file" if asset_metadata_id(fields) else "reference"
            url = fields.get("url")
            label = fields.get("title") or fields.get("name") or fields.get("label") or url
            label = label if isinstance(label, str) and label.strip() else "Archived reference"
            if isinstance(url, str) and _safe_http_url(url):
                citations.append(
                    Citation(source_type=source_type, label=label, state="available", url=url)
                )
            elif asset_metadata_id(fields) and resolve_attachment is not None:
                asset = resolve_attachment("file", fields)
                citations.append(
                    Citation(
                        source_type=source_type,
                        label=asset.original_name or label,
                        url=asset.url,
                        state="available" if asset.found else "missing",
                    )
                )
            else:
                citations.append(
                    Citation(
                        source_type=source_type,
                        label=label,
                        state="unsupported" if url else "missing",
                    )
                )
    return citations


_POINTER_KINDS = {
    "image_asset_pointer": "image",
    "audio_asset_pointer": "audio",
    "video_asset_pointer": "video",
    "file_asset_pointer": "file",
}


def build_source_content(
    source: dict[str, Any],
    metadata: dict[str, Any],
    resolve_attachment: Callable[[str, dict[str, Any]], Attachment] | None,
) -> tuple[str | None, list[TypedPart], list[Attachment], list[RenderSegment]]:
    """Format ordered source parts using the existing transcript segment pipeline."""
    raw = source.get("parts")
    if not isinstance(raw, list):
        if isinstance(source.get("text"), str):
            raw = (
                [source]
                if source.get("content_type") == "audio_transcription"
                else [source["text"]]
            )
        elif source.get("content_type") not in (None, "text", "multimodal_text"):
            raw = [source]
        else:
            raw = []
    parts: list[TypedPart] = []
    attachments: list[Attachment] = []
    segments: list[RenderSegment] = []
    text: list[str] = []
    pending: list[str] = []

    def flush_text() -> None:
        if pending:
            display = resolve_inline_citations("\n".join(pending), metadata)
            segments.extend(build_render_segments(display, []))
            pending.clear()

    for value in raw:
        payload = value if isinstance(value, dict) else {}
        source_type = payload.get("content_type")
        if isinstance(value, str):
            parts.append(TextPart(kind="text", text=value))
            text.append(value)
            pending.append(value)
            continue
        if source_type == "audio_transcription" and isinstance(payload.get("text"), str):
            flush_text()
            transcript = payload["text"]
            parts.append(TextPart(kind="transcription", text=transcript))
            text.append(transcript)
            if transcript:
                segments.append(
                    FallbackSegment(
                        kind="fallback", text=transcript, fallback_label="Transcription"
                    )
                )
            continue
        flush_text()
        pointer_kind = _POINTER_KINDS.get(source_type) if isinstance(source_type, str) else None
        if pointer_kind and resolve_attachment is not None:
            attachment_index = len(attachments)
            attachments.append(resolve_attachment(pointer_kind, payload))
            parts.append(MediaPart(kind=pointer_kind, attachment_index=attachment_index))
            segments.append(AttachmentSegment(kind="attachment", attachment_index=attachment_index))
        else:
            label = source_type if isinstance(source_type, str) else None
            parts.append(UnknownPart(source_type=label, source_value=value))
            segments.append(
                FallbackSegment(
                    kind="fallback",
                    text=json.dumps(value, ensure_ascii=True, indent=2),
                    fallback_label=f"Archived content ({label})" if label else "Archived content",
                )
            )
    flush_text()
    metadata_attachments = metadata.get("attachments")
    if resolve_attachment is not None and isinstance(metadata_attachments, list):
        embedded_ids = {attachment.source_id for attachment in attachments}
        for entry in metadata_attachments:
            asset_id = asset_metadata_id(entry)
            if asset_id is None or asset_id in embedded_ids:
                continue
            attachment = resolve_attachment("file", entry)
            index = len(attachments)
            attachments.append(attachment)
            parts.append(MediaPart(kind="file", attachment_index=index))
            segments.append(AttachmentSegment(kind="attachment", attachment_index=index))
            embedded_ids.add(asset_id)
    return "\n".join(text) or None, parts, attachments, segments
