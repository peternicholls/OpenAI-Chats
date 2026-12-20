"""Catalog approved export corpora without exposing raw source members."""

import hashlib
import json
import sqlite3
from collections import defaultdict
from collections.abc import Iterator
from pathlib import PurePosixPath
from typing import Any

from chatgpt_archive.export_members import ExportMember

_FILE_CORPORA = {
    "library_files.json": "library",
    "codex.json": "codex",
    "shared_conversations.json": "shared_conversations",
    "message_feedback.json": "message_feedback",
    "group_chats.json": "group_chats",
    "conversation_summaries.json": "conversation_summaries",
}

_CORPUS_FIELDS = {
    "library": (
        "file_name",
        "name",
        "mime_type",
        "file_size_bytes",
        "library_file_category",
        "conversation_id",
        "origination_thread_id",
        "state",
        "created_at",
    ),
    "codex": ("title", "archived"),
    "shared_conversations": ("title", "conversation_id", "is_anonymous"),
    "message_feedback": ("conversation_id", "rating", "create_time", "update_time"),
    "group_chats": ("name", "title", "created_at", "updated_at"),
    "sites": (
        "title",
        "name",
        "slug",
        "status",
        "kind",
        "provider",
        "version_number",
        "project_id",
    ),
    "conversation_summaries": ("summary",),
}
CORPORA = frozenset(_CORPUS_FIELDS)
_SITE_RECORDS = {
    "habitat_app_project",
    "habitat_app_version",
    "habitat_app_repository",
    "habitat_app_workspace",
    "habitat_app_deployment",
    "cloudflare_worker",
}


def member_corpus(name: str) -> str | None:
    parts = PurePosixPath(name).parts
    if len(parts) <= 2 and parts[-1] in _FILE_CORPORA:
        return _FILE_CORPORA[parts[-1]]
    if "sites" in parts[:2] and len(parts) >= 2 and name.endswith(".json"):
        return "sites"
    return None


def _items(corpus: str, payload: Any) -> Iterator[dict]:
    if corpus == "sites":
        if (
            isinstance(payload, dict)
            and isinstance(payload.get("corpus"), str)
            and payload["corpus"] in _SITE_RECORDS
        ):
            yield payload
        return
    if isinstance(payload, dict):
        container = {"library": "files", "group_chats": "chats"}.get(corpus)
        payload = payload.get(container) if container else [payload]
    if isinstance(payload, list):
        for record in payload:
            if not isinstance(record, dict):
                continue
            if corpus == "conversation_summaries" and "conversation_id" not in record:
                for source_id, summary in record.items():
                    if isinstance(summary, str):
                        yield {"conversation_id": source_id, "summary": summary}
            else:
                yield record


def _indexed_record(corpus: str, name: str, record: dict) -> tuple[str, dict] | None:
    key_order = {
        "library": ("file_id", "id"),
        "conversation_summaries": ("conversation_id",),
    }.get(corpus, ("id",))
    source_id = next(
        (
            record[key]
            for key in key_order
            if isinstance(record.get(key), str) and record[key].strip()
        ),
        None,
    )
    payload = record
    if corpus == "sites":
        site = record.get("metadata")
        payload = site if isinstance(site, dict) else {}
        source_id = source_id or name.split("sites/", 1)[-1].removesuffix(".json")
    if not source_id:
        return None
    fields = {
        key: payload[key]
        for key in _CORPUS_FIELDS[corpus]
        if type(payload.get(key)) in (str, int, float, bool)
    }
    if corpus == "codex" and isinstance(record.get("turns"), list):
        fields["turn_count"] = len(record["turns"])
    if corpus == "sites":
        fields["kind"] = record["corpus"]
    return source_id, fields


def index_auxiliary_records(
    conn: sqlite3.Connection, export_id: str, members: list[ExportMember]
) -> tuple[int, int]:
    """Index supported schemas and leave all other bytes in the member inventory."""
    from chatgpt_archive.importer import ConflictingKeyError, _unique_object

    seen = new = 0
    for member in members:
        corpus = member_corpus(member.name)
        if not corpus or member.status != "preserved" or member.staged is None:
            continue
        try:
            payload = json.loads(
                member.staged.read_bytes(), object_pairs_hook=_unique_object
            )
        except (ValueError, UnicodeError, RecursionError, ConflictingKeyError):
            continue
        for index, raw in enumerate(_items(corpus, payload)):
            indexed = _indexed_record(corpus, member.name, raw)
            if indexed is None:
                continue
            source_id, fields = indexed
            revision = hashlib.sha256(
                json.dumps(raw, sort_keys=True).encode("ascii")
            ).hexdigest()
            seen += 1
            new += conn.execute(
                """INSERT OR IGNORE INTO auxiliary_records (corpus, source_id, revision, fields)
                   VALUES (?, ?, ?, ?)""",
                (corpus, source_id, revision, json.dumps(fields)),
            ).rowcount
            conn.execute(
                """INSERT OR IGNORE INTO auxiliary_provenance (record_id, export_id, ordinal, record_index)
                   SELECT id, ?, ?, ? FROM auxiliary_records WHERE corpus = ? AND source_id = ? AND revision = ?""",
                (export_id, member.ordinal, index, corpus, source_id, revision),
            )
    return seen, new


def list_records(
    conn: sqlite3.Connection,
    corpus: str,
    *,
    limit: int = 30,
    cursor: int = 0,
    source_id: str | None = None,
) -> dict:
    """Read reviewed fields and source provenance, paged by durable row identity."""
    if corpus not in CORPORA:
        raise PermissionError("This corpus is outside the archive read views")
    if not (1 <= limit <= 100 and 0 <= cursor <= 2**63 - 1):
        raise ValueError("Invalid archive record pagination")
    records = conn.execute(
        """SELECT id, source_id, revision, fields FROM auxiliary_records
           WHERE corpus = ? AND id > ? AND (? IS NULL OR source_id = ?)
           ORDER BY id LIMIT ?""",
        (corpus, cursor, source_id, source_id, limit + 1),
    ).fetchall()
    visible = records[:limit]
    provenance = defaultdict(list)
    if visible:
        ids = [row["id"] for row in visible]
        placeholders = ",".join("?" for _ in ids)
        for row in conn.execute(
            f"""SELECT p.record_id, p.export_id, p.record_index, m.name FROM auxiliary_provenance p
                JOIN export_members m ON p.export_id = m.export_id AND p.ordinal = m.ordinal
                WHERE p.record_id IN ({placeholders}) ORDER BY p.export_id, p.ordinal, p.record_index""",
            ids,
        ):
            provenance[row["record_id"]].append(
                {
                    "export_id": row["export_id"],
                    "member": row["name"],
                    "record_index": row["record_index"],
                }
            )
    return {
        "records": [
            {
                "corpus": corpus,
                "source_id": row["source_id"],
                "revision": row["revision"],
                "fields": json.loads(row["fields"]),
                "provenance": provenance[row["id"]],
            }
            for row in visible
        ],
        "next_cursor": str(visible[-1]["id"]) if len(records) > limit else None,
    }
