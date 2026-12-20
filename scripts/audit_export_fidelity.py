"""Compare a ChatGPT export ZIP to SQLite. Prints aggregate counts only."""
import argparse
import collections
import json
import pathlib
import re
import sqlite3
import zipfile


def audit(database, export):
    counts = collections.Counter()
    fields = collections.defaultdict(collections.Counter)
    auxiliary = []
    with sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True) as db:
        db.row_factory = sqlite3.Row
        db.execute("BEGIN")
        with zipfile.ZipFile(export) as archive:
            files = [item for item in archive.infolist() if not item.is_dir()]
            parts = [
                item for item in files
                if re.fullmatch(
                    r"conversations(?:-[0-9]+)?\.json",
                    pathlib.PurePosixPath(item.filename).name,
                )
            ]
            counts["conversation_files"] = len(parts)
            for item in files:
                if item in parts:
                    continue
                name = pathlib.PurePosixPath(item.filename)
                counts["other_files:" + (name.suffix.lower() or "(none)")] += 1
                if len(name.parts) == 1 and name.suffix == ".json":
                    data = json.loads(archive.read(item))
                    auxiliary.append({
                        "file": name.name,
                        "type": type(data).__name__,
                        "entries": len(data) if isinstance(data, (dict, list)) else None,
                    })
            for item in parts:
                for conversation in json.loads(archive.read(item)):
                    if not conversation:
                        counts["empty_conversations"] += 1
                        continue
                    counts["source_conversations"] += 1
                    cid = conversation.get("id") or conversation.get("conversation_id")
                    row = db.execute(
                        "SELECT * FROM conversations WHERE openai_id=?", (cid,)
                    ).fetchone()
                    counts["matched_conversations" if row else "missing_conversations"] += 1
                    fields["conversation"].update(
                        k for k, v in conversation.items() if v is not None
                    )
                    if row:
                        for key in ("title", "create_time", "update_time", "is_archived"):
                            if conversation.get(key) is not None:
                                outcome = "equal" if conversation[key] == row[key] else "different"
                                counts["conversation:" + key + ":" + outcome] += 1
                        if conversation.get("current_node"):
                            outcome = (
                                "equal" if conversation["current_node"] == row["source_current_node"]
                                else "different"
                            )
                            counts["current_node:" + outcome] += 1
                        messages = {
                            m["openai_id"]: m for m in db.execute(
                                "SELECT * FROM messages WHERE conversation_id=? ORDER BY id",
                                (row["id"],),
                            )
                        }
                    else:
                        messages = {}
                    mapping = conversation.get("mapping") or {}
                    path = set()
                    current = conversation.get("current_node")
                    while current in mapping and current not in path:
                        path.add(current)
                        node = mapping[current]
                        current = node.get("parent") if isinstance(node, dict) else None
                    if current:
                        counts["broken_current_paths"] += 1
                    counts["database_nodes_absent_from_export"] += len(messages.keys() - mapping.keys())
                    for nid, node in mapping.items():
                        if not isinstance(node, dict) or not isinstance(node.get("message"), dict):
                            counts["structural_nodes"] += 1
                            continue
                        message = node["message"]
                        content = message.get("content") or {}
                        metadata = message.get("metadata") or {}
                        counts["source_messages"] += 1
                        counts["on_current_path" if nid in path else "off_current_path"] += 1
                        fields["content_type"][str(content.get("content_type"))] += 1
                        fields["message_metadata"].update(k for k, v in metadata.items() if v is not None)
                        for key in ("thoughts", "content", "parts", "source_analysis_msg_id"):
                            if content.get(key):
                                counts["content_field:" + key] += 1
                        stored = messages.get(nid)
                        if stored is None:
                            counts["missing_messages"] += 1
                            continue
                        counts["matched_messages"] += 1
                        counts["payload_present" if stored["source_payload"] else "payload_absent"] += 1
                        try:
                            saved_metadata = json.loads(stored["metadata"] or "{}")
                        except (ValueError, TypeError):
                            saved_metadata = {}
                        if metadata:
                            if metadata == saved_metadata:
                                counts["metadata_equal"] += 1
                            elif not saved_metadata:
                                counts["metadata_empty"] += 1
                            else:
                                counts["metadata_different"] += 1
                        if nid not in path:
                            counts["off_path_hidden" if stored["is_hidden"] else "off_path_visible"] += 1
                        for key, source, saved in (
                            ("parent", node.get("parent"), stored["parent_id"]),
                            ("role", (message.get("author") or {}).get("role"), stored["author_role"]),
                            ("content_type", content.get("content_type"), stored["content_type"]),
                        ):
                            if source is not None:
                                outcome = "equal" if source == saved else "different"
                                counts["message:" + key + ":" + outcome] += 1
    return {"counts": dict(counts), "fields": {k: dict(v) for k, v in fields.items()},
            "auxiliary": auxiliary}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=pathlib.Path)
    parser.add_argument("export", type=pathlib.Path)
    args = parser.parse_args()
    print(json.dumps(audit(args.database, args.export), indent=2, sort_keys=True))
