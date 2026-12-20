"""Read-only action card and checklist reconstruction."""

import pytest

from api.services.formatting_service import build_render_segments

CHECKLIST = """{@body const items=[["T-1","Test row"],["T-2","Another row"]]}
{@body const [states,setStates]=DIL.useState({})}
<card gap={3}><title size="lg">Example</title><caption>Two tasks</caption>
<table>{#each items as item}
<table-row><table-cell>{item[1]}<caption>{item[0]}</caption></table-cell>
<table-cell><checkbox checked={states[item[0]]==="Done"}/></table-cell>
<table-cell><checkbox checked={states[item[0]]==="Dismiss"}/></table-cell></table-row>
{/each}</table>
<button block onClick={()=>GenUI.issueNewTurn("example")}>Submit changes</button></card>"""


def test_saved_state_overrides_later_reply():
    (checklist,) = build_render_segments(CHECKLIST, [])
    checklist.restore(
        {"view_state": {"root": {"states": {"T-2": "Done"}}}}, ["Dismiss T-2"]
    )
    assert checklist.selection_source == "saved"
    assert [x.selection for x in checklist.items] == [None, "Done"]


@pytest.mark.parametrize(
    ("replies", "expected"),
    [
        (["Done T-1; Dismiss T-2"], ["Done", "Dismiss"]),
        (["Dismiss T-2"], [None, "Dismiss"]),
        (["Dismiss T-2", "Done T-2"], [None, None]),
        (["Done T-1, UNKNOWN"], [None, None]),
        (["Please dismiss T-2"], [None, None]),
    ],
)
def test_requires_explicit_unambiguous_local_reply(replies, expected):
    (checklist,) = build_render_segments(CHECKLIST, [])
    checklist.restore({}, replies)
    assert [x.selection for x in checklist.items] == expected


def test_inert_actions_and_automation_preserve_order():
    contents = (
        '<DisplayAutomation automation_id="sample-123"/>\n'
        '<box>{#each [{id:"T-1",name:"Visitor’s guide"}] as item}'
        '<row><box>{item.name}</box><col><button size="sm" variant="ghost" '
        'onClick={()=>GenUI.issueNewTurn("Done "+item.id)}>Done</button></col></row>'
        "{/each}</box>\nAfter"
    )
    reference, layout, after = build_render_segments(contents, [])
    assert reference.node.kind == "automation"
    assert "GenUI" not in layout.model_dump_json()
    assert layout.node.children[0].children[1].children[0].variant == "ghost"
    assert after.text == "After"
    assert (
        build_render_segments(contents.replace("GenUI.issueNewTurn", "run"), [])[1].kind
        == "fallback"
    )
    fenced = "~~~\n" + contents + "\n~~~"
    assert build_render_segments(fenced, [])[0].text == fenced


def test_malformed_or_unrecognised_controls_remain_inert():
    for content in [
        CHECKLIST.replace("T-2", "T-1"),
        CHECKLIST.replace("items=[", "items=fetch(["),
        CHECKLIST.replace("</card>", "<script>alert(1)</script></card>"),
    ]:
        assert build_render_segments(content, [])[0].kind == "fallback"
