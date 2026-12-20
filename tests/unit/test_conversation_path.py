import pytest

from chatgpt_archive.conversation_path import project_path


def _node(parent, timestamp=None):
    return {"parent": parent, "message": {"create_time": timestamp}}


def test_source_path_includes_structural_ancestors_and_excludes_edits():
    mapping = {
        "edit": _node("root", 2),
        "root": {"parent": None},
        "question": _node("root", 1),
        "answer": _node("question", 3),
    }
    result = project_path({"mapping": mapping, "current_node": "answer"})
    assert result.selected_node_ids == ["root", "question", "answer"]
    assert not result.diagnostics


@pytest.mark.parametrize(
    ("current", "parent", "diagnostic"),
    [
        (None, None, "missing_current_node"),
        ("no-such-node", None, "unknown_current_node"),
        ("child", "no-parent", "missing_parent"),
        ("child", "child", "cycle"),
    ],
)
def test_invalid_graph_has_a_stable_fallback(current, parent, diagnostic):
    record = {
        "mapping": {
            "child": _node(parent, 4),
            "b": _node(None, 1),
            "a": _node(None, 1),
        },
        "current_node": current,
    }
    result = project_path(record)
    assert result.selected_node_ids == ["a", "b", "child"]
    assert diagnostic in result.diagnostics
