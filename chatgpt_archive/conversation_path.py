"""Resolve a saved conversation's parent links without discarding alternate nodes."""

import json
import sqlite3
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class ConversationPath:
    selected_node_ids: list[str]
    diagnostics: list[str]


def project_path(record: dict[str, Any]) -> ConversationPath:
    """Follow the saved current node, falling back to timestamp and node ID."""
    mapping = record.get("mapping", {})
    current = record.get("current_node")
    path = []
    visited = set()
    if current is None:
        diagnostic = "missing_current_node"
    elif current not in mapping or mapping[current] is None:
        diagnostic = "unknown_current_node"
    else:
        diagnostic = ""
        while current is not None:
            if not isinstance(current, str):
                diagnostic = "invalid_parent"
                break
            if current in visited:
                diagnostic = "cycle"
                break
            if current not in mapping or mapping[current] is None:
                diagnostic = "missing_parent"
                break
            path.append(current)
            visited.add(current)
            current = mapping[current].get("parent")
        if not diagnostic:
            return ConversationPath(path[::-1], [])

    def sort_key(node_id: str) -> tuple[bool, float, str]:
        message = mapping[node_id].get("message") or {}
        timestamp = message.get("create_time")
        if type(timestamp) in (float, int):
            return False, timestamp, node_id
        return True, 0, node_id

    return ConversationPath(
        sorted((key for key, node in mapping.items() if node), key=sort_key),
        [diagnostic],
    )


def read_revision(
    conn: sqlite3.Connection, conversation_id: str, revision: str
) -> dict[str, Any] | None:
    """Read the exact retained revision for this conversation."""
    row = conn.execute(
        "SELECT record_json FROM source_revisions WHERE conversation_id = ? AND digest = ?",
        (conversation_id, revision),
    ).fetchone()
    return json.loads(row[0]) if row else None
