"""Read-only comparison of stored source fields against a local export."""

import argparse
import hashlib
import json
import sqlite3
import tempfile
from collections import Counter, defaultdict
from collections.abc import Iterable, Iterator
from contextlib import closing, contextmanager
from dataclasses import asdict, dataclass
from pathlib import Path, PurePosixPath
from typing import Any

from chatgpt_archive.conversation_path import project_path
from chatgpt_archive.db import ensure_source_evidence_fields
from chatgpt_archive.export_members import (
    ExportMember,
    export_identity,
    snapshot_members,
    source_store,
)
from chatgpt_archive.importer import (
    _is_conversation_filename,
    _iter_archive,
    _normalize_conversation,
    _select_payloads,
    load_conversations_json,
)
from chatgpt_archive.media import imported_media_dir
from chatgpt_archive.models import SourceRevision


@dataclass(frozen=True)
class Finding:
    conversation_id: str
    node_id: str | None
    field: str
    status: str
    source_member: str | None = None


class _TrackedObject(dict):
    """Keep duplicate keys visible in a dry run."""

    def __init__(self, pairs: list[tuple[str, Any]]):
        super().__init__()
        self.duplicates: set[str] = set()
        self.duplicate_ids: list[Any] = []
        for key, value in pairs:
            if key in self:
                self.duplicates.add(key)
                if key in ("id", "conversation_id"):
                    self.duplicate_ids.append(value)
            else:
                self[key] = value


def _compare(stored: object, expected: object, *, json_field: bool = False) -> str:
    if json_field and stored is not None:
        try:
            stored = json.loads(str(stored))
        except ValueError:
            return "conflicting"
    if json_field:
        equal = json.dumps(stored, sort_keys=True) == json.dumps(
            expected, sort_keys=True
        )
    else:
        equal = stored == expected
    if equal:
        return "equal"
    if stored is None or (json_field and stored == {}):
        return "missing"
    return "conflicting"


def _has_duplicate_keys(value: Any) -> bool:
    if isinstance(value, _TrackedObject):
        return bool(value.duplicates) or any(map(_has_duplicate_keys, value.values()))
    return isinstance(value, list) and any(map(_has_duplicate_keys, value))


def _reconcile(
    conn: sqlite3.Connection,
    source: Iterable[tuple[str, Any]],
    *,
    apply: bool = False,
    selected_conversation: str | None = None,
    selected_node: str | None = None,
    proposals: list[Finding] | None = None,
) -> list[Finding]:
    conn.row_factory = sqlite3.Row
    source_records = defaultdict(list)
    findings = []
    duplicate_nodes: dict[str, set[str]] = defaultdict(set)
    ambiguous_conversations: set[str] = set()
    for member, record in source:
        if isinstance(record, _TrackedObject) and record:
            if selected_conversation is not None:
                if selected_conversation in record.duplicate_ids:
                    ambiguous_conversations.add(selected_conversation)
                if selected_conversation not in (
                    record.get("id"),
                    record.get("conversation_id"),
                ):
                    continue
            chat = _normalize_conversation(record)
            source_records[chat.openai_id].append((member, chat, record))
            if record.duplicates & {"id", "conversation_id", "mapping", "current_node"}:
                ambiguous_conversations.add(chat.openai_id)
            mapping = record.get("mapping")
            if isinstance(mapping, _TrackedObject):
                duplicate_nodes[chat.openai_id].update(mapping.duplicates)
                duplicate_nodes[chat.openai_id].update(
                    key for key, value in mapping.items() if _has_duplicate_keys(value)
                )
    can_link_revision = (apply or proposals is not None) and conn.execute(
        "SELECT 1 FROM sqlite_master WHERE name = 'source_revisions'"
    ).fetchone() is not None
    database_ids = set()
    query = "SELECT * FROM conversations"
    if selected_conversation is not None:
        conversations = conn.execute(
            query + " WHERE openai_id = ?", (selected_conversation,)
        )
    else:
        conversations = conn.execute(query + " ORDER BY openai_id")
    for conversation in conversations:
        conversation_id = conversation["openai_id"]
        database_ids.add(conversation_id)
        candidates = source_records.get(conversation_id, [])
        if len(candidates) != 1 or conversation_id in ambiguous_conversations:
            findings.append(
                Finding(
                    conversation_id,
                    None,
                    "conversation",
                    (
                        "duplicate_source"
                        if candidates or conversation_id in ambiguous_conversations
                        else "absent_source"
                    ),
                )
            )
            continue
        member, chat, record = candidates[0]
        current_status = _compare(
            dict(conversation).get("source_current_node"), chat.current_node
        )
        if selected_node is None:
            findings.append(
                Finding(
                    conversation_id, None, "source_current_node", current_status, member
                )
            )
        # The selected node belongs to a specific saved revision.
        if (
            (apply or proposals is not None)
            and selected_node is None
            and current_status == "missing"
            and conversation["update_time"] == chat.update_time
        ):
            if proposals is not None:
                proposals.append(
                    Finding(
                        conversation_id, None, "source_current_node", "proposed", member
                    )
                )
            if apply:
                conn.execute(
                    "UPDATE conversations SET source_current_node = ? WHERE id = ?",
                    (chat.current_node, conversation["id"]),
                )
                findings.append(
                    Finding(
                        conversation_id, None, "source_current_node", "filled", member
                    )
                )
        if proposals is not None and selected_node is None:
            findings.extend(_revision_findings(conn, conversation, record, member))
        candidate_revision = None
        selected_ids: set[str] = set()
        if (
            can_link_revision
            and selected_node is None
            and current_status != "conflicting"
            and not dict(conversation).get("source_revision")
            and chat.update_time is not None
            and conversation["update_time"] == chat.update_time
        ):
            digest = SourceRevision.from_record(conversation_id, record).digest
            if conn.execute(
                "SELECT 1 FROM source_revisions WHERE conversation_id = ? AND digest = ?",
                (conversation_id, digest),
            ).fetchone():
                candidate_revision = digest
                selected_ids = set(project_path(record).selected_node_ids)
        messages = defaultdict(list)
        for row in conn.execute(
            "SELECT * FROM messages WHERE conversation_id = ? ORDER BY id",
            (conversation["id"],),
        ):
            messages[row["openai_id"]].append(dict(row))

        node_ids = (
            messages.keys() | chat.messages.keys() | duplicate_nodes[conversation_id]
        )
        for node_id in (
            [selected_node] if selected_node is not None else sorted(node_ids)
        ):
            rows = messages.get(node_id, [])
            message = chat.messages.get(node_id)
            if node_id in duplicate_nodes[conversation_id]:
                findings.append(
                    Finding(
                        conversation_id, node_id, "message", "duplicate_source", member
                    )
                )
            if node_id in selected_ids and (
                len(rows) > 1 or node_id in duplicate_nodes[conversation_id]
            ):
                candidate_revision = None
            if len(rows) > 1:
                findings.append(
                    Finding(
                        conversation_id,
                        node_id,
                        "message",
                        "duplicate_database",
                        member,
                    )
                )
            elif node_id in duplicate_nodes[conversation_id]:
                continue
            elif message is None and not rows:
                findings.append(
                    Finding(conversation_id, node_id, "message", "absent_both", member)
                )
            elif message is None:
                findings.append(
                    Finding(conversation_id, node_id, "message", "absent_source")
                )
            elif not rows:
                findings.append(
                    Finding(
                        conversation_id, node_id, "message", "absent_database", member
                    )
                )
            else:
                fields = ("content", "parent_id", "metadata", "source_payload")
                statuses = {}
                for field in fields:
                    status = _compare(
                        rows[0].get(field),
                        getattr(message, field),
                        json_field=field in ("metadata", "source_payload"),
                    )
                    statuses[field] = status
                    findings.append(
                        Finding(conversation_id, node_id, field, status, member)
                    )
                if node_id in selected_ids and "conflicting" in statuses.values():
                    candidate_revision = None
                if (
                    (not apply and proposals is None)
                    or statuses["content"] != "equal"
                    or "conflicting" in statuses.values()
                ):
                    continue
                for field in ("metadata",) if selected_node is not None else fields[1:]:
                    if statuses[field] != "missing":
                        continue
                    if proposals is not None:
                        proposals.append(
                            Finding(conversation_id, node_id, field, "proposed", member)
                        )
                    if not apply:
                        continue
                    value = getattr(message, field)
                    if field in ("metadata", "source_payload"):
                        value = json.dumps(value)
                    conn.execute(
                        f"UPDATE messages SET {field} = ? WHERE id = ?",
                        (value, rows[0]["id"]),
                    )
                    findings.append(
                        Finding(conversation_id, node_id, field, "filled", member)
                    )

        if candidate_revision is not None:
            if proposals is not None:
                proposals.append(
                    Finding(
                        conversation_id, None, "source_revision", "proposed", member
                    )
                )
            if apply:
                conn.execute(
                    "UPDATE conversations SET source_revision = ? WHERE id = ?",
                    (candidate_revision, conversation["id"]),
                )
                findings.append(
                    Finding(conversation_id, None, "source_revision", "filled", member)
                )

    for conversation_id in sorted(source_records.keys() - database_ids):
        status = (
            "duplicate_source"
            if len(source_records[conversation_id]) > 1
            or conversation_id in ambiguous_conversations
            else "absent_database"
        )
        member, _, _ = source_records[conversation_id][0]
        findings.append(Finding(conversation_id, None, "conversation", status, member))
        findings.extend(
            Finding(conversation_id, node_id, "message", "duplicate_source")
            for node_id in sorted(duplicate_nodes[conversation_id])
            if selected_node is None or node_id == selected_node
        )
    if selected_conversation is not None and not findings:
        status = (
            "duplicate_source"
            if selected_conversation in ambiguous_conversations
            else "absent_both"
        )
        findings.append(Finding(selected_conversation, None, "conversation", status))
    return findings


def _revision_findings(
    conn: sqlite3.Connection, conversation: sqlite3.Row, record: dict, member: str
) -> Iterator[Finding]:
    key = conversation["openai_id"]
    digest = SourceRevision.from_record(key, record).digest
    table = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE name = 'source_revisions'"
    ).fetchone()
    stored = {}
    if table:
        stored = {
            row[0]: row[1]
            for row in conn.execute(
                "SELECT digest, record_json FROM source_revisions WHERE conversation_id = ?",
                (key,),
            )
        }
    status = "equal" if digest in stored else "conflicting" if stored else "missing"
    yield Finding(key, None, "source_revision", status, member)
    selected = stored.get(dict(conversation).get("source_revision"))
    previous = json.loads(selected) if selected else {}
    for field in sorted((record.keys() | previous.keys()) - {"mapping"}):
        yield Finding(
            key, None, f"record.{field}", _field_status(previous, record, field), member
        )
    mapping = record.get("mapping", {})
    prior_mapping = previous.get("mapping", {})
    for node_id, value in mapping.items():
        node = value or {}
        if node.get("message") is None:
            yield Finding(key, node_id, "node", "structural_source", member)
        prior_node = prior_mapping.get(node_id) or {}
        for field in sorted(node.keys() | prior_node.keys()):
            yield Finding(
                key,
                node_id,
                f"node.{field}",
                _field_status(prior_node, node, field),
                member,
            )
    for node_id in sorted(prior_mapping.keys() - mapping.keys()):
        yield Finding(key, node_id, "node", "absent_source", member)


def _field_status(stored: dict, source: dict, field: str) -> str:
    if field not in source:
        return "absent_source"
    if field not in stored:
        return "missing"
    return "equal" if stored[field] == source[field] else "conflicting"


def _database_state(conn: sqlite3.Connection) -> str:
    digest = hashlib.sha256()
    for statement in conn.iterdump():
        digest.update(statement.encode("utf-8"))
        digest.update(b"\n")
    return digest.hexdigest()


@contextmanager
def _snapshot(
    database: Path, source: Path, backup: Path | None = None
) -> Iterator[list[ExportMember]]:
    excluded = {
        database,
        database.with_name(database.name + "-wal"),
        database.with_name(database.name + "-shm"),
        database.with_name(database.name + "-journal"),
        source_store(database),
        imported_media_dir(database),
    }
    if backup is not None:
        excluded.add(backup)
    with tempfile.TemporaryDirectory(prefix="openai-fidelity-review-") as path:
        yield snapshot_members(source.absolute(), Path(path), excluded, None)


def _conversation_records(members: list[ExportMember]) -> Iterator[tuple[str, Any]]:
    candidates = {
        member.name: member.staged
        for member in members
        if member.status == "preserved"
        and len(PurePosixPath(member.name).parts) <= 2
        and _is_conversation_filename(PurePosixPath(member.name).name)
    }
    for name in _select_payloads(list(candidates)):
        staged = candidates[name]
        assert staged is not None
        for record in load_conversations_json(staged, object_pairs_hook=_TrackedObject):
            yield name, record


def _member_findings(
    conn: sqlite3.Connection, members: list[ExportMember]
) -> list[Finding]:
    table = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE name = 'export_members'"
    ).fetchone()
    stored = defaultdict(set)
    if table:
        for name, digest in conn.execute(
            "SELECT DISTINCT name, digest FROM export_members WHERE digest IS NOT NULL"
        ):
            stored[name].add(digest)
    return [
        Finding(
            "",
            None,
            "member",
            member.status
            if member.status != "preserved"
            else "equal"
            if member.digest in stored[member.name]
            else "conflicting"
            if stored[member.name]
            else "missing",
            member.name,
        )
        for member in members
    ]


def _build_plan(
    conn: sqlite3.Connection,
    database: Path,
    members: list[ExportMember],
    conversation_id: str | None,
    node_id: str | None,
) -> dict:
    state = _database_state(conn)
    file_findings = _member_findings(conn, members)
    proposed: list[Finding] = []
    findings = (
        _reconcile(
            conn,
            _conversation_records(members),
            proposals=proposed,
            selected_conversation=conversation_id,
            selected_node=node_id,
        )
        + file_findings
    )
    plan = {
        "version": 1,
        "database": str(database),
        "database_state": state,
        "source_identity": export_identity(members),
        "scope": {"conversation_id": conversation_id, "node_id": node_id},
        "counts": dict(Counter(finding.status for finding in findings)),
        "findings": [asdict(finding) for finding in findings],
        "proposed": [asdict(finding) for finding in proposed],
    }
    return {**plan, "plan_id": _plan_id(plan)}


def _plan_id(plan: dict) -> str:
    body = {key: value for key, value in plan.items() if key != "plan_id"}
    return hashlib.sha256(json.dumps(body, sort_keys=True).encode("ascii")).hexdigest()


def create_reviewed_plan(
    database: Path,
    source: Path,
    *,
    conversation_id: str | None = None,
    node_id: str | None = None,
) -> dict:
    """Inventory the database without writing and prepare an exact plan for review."""
    if node_id is not None and conversation_id is None:
        raise ValueError("node_id requires conversation_id")
    database = database.resolve()
    with _snapshot(database, source) as members:
        with closing(sqlite3.connect(database.as_uri() + "?mode=ro", uri=True)) as conn:
            conn.execute("BEGIN")
            return _build_plan(conn, database, members, conversation_id, node_id)


def _review_backup(database_uri: str, backup: Path, state: str) -> None:
    if backup.exists():
        with closing(sqlite3.connect(backup.as_uri() + "?mode=ro", uri=True)) as saved:
            if _database_state(saved) != state:
                raise ValueError(
                    "Existing backup differs from the reviewed database state"
                )
        return
    # Publish only a complete SQLite snapshot. No copy ever truncates an existing backup.
    with tempfile.TemporaryDirectory(
        prefix=".reconciliation-", dir=backup.parent
    ) as path:
        staged = Path(path) / "backup.db"
        staged.touch(mode=0o600, exist_ok=False)
        with closing(sqlite3.connect(database_uri + "?mode=ro", uri=True)) as source:
            with closing(sqlite3.connect(staged)) as destination:
                source.backup(destination)
                if destination.execute("PRAGMA quick_check").fetchall() != [("ok",)]:
                    raise sqlite3.DatabaseError("Backup verification failed")
        backup.hardlink_to(staged)


def apply_reviewed_plan(database: Path, source: Path, backup: Path, plan: dict) -> dict:
    """Apply exactly one reviewed plan, with an atomic receipt and resumable backup."""
    database = database.resolve()
    backup = backup.resolve()
    if database == backup:
        raise ValueError("Backup must be separate from the database")
    if (
        plan.get("version") != 1
        or plan.get("database") != str(database)
        or plan.get("plan_id") != _plan_id(plan)
    ):
        raise ValueError("Invalid reviewed plan for this database")
    scope = plan.get("scope")
    if not isinstance(scope, dict):
        raise ValueError("Reviewed plan is missing its scope")
    conversation_id = scope.get("conversation_id")
    node_id = scope.get("node_id")
    if (node_id is not None and conversation_id is None) or any(
        value is not None and not isinstance(value, str)
        for value in (conversation_id, node_id)
    ):
        raise ValueError("Invalid reviewed plan scope")
    uri = database.as_uri()
    with closing(sqlite3.connect(uri + "?mode=rw", uri=True)) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        table = conn.execute(
            "SELECT 1 FROM sqlite_master WHERE name = 'reconciliation_receipts'"
        ).fetchone()
        if table:
            receipt = conn.execute(
                "SELECT receipt FROM reconciliation_receipts WHERE plan_id = ?",
                (plan["plan_id"],),
            ).fetchone()
            if receipt:
                return json.loads(receipt[0])
        with _snapshot(database, source, backup) as members:
            if _build_plan(conn, database, members, conversation_id, node_id) != plan:
                raise ValueError("Reviewed plan is stale; review a new inventory")
            _review_backup(uri, backup, plan["database_state"])
            if node_id is None:
                ensure_source_evidence_fields(conn)
            findings = _reconcile(
                conn,
                _conversation_records(members),
                apply=True,
                selected_conversation=conversation_id,
                selected_node=node_id,
            )
            applied = [asdict(item) for item in findings if item.status == "filled"]
            if [{**item, "status": "proposed"} for item in applied] != plan["proposed"]:
                raise ValueError("Reviewed changes differed during application")
        receipt = {
            "plan_id": plan["plan_id"],
            "backup": str(backup),
            "applied": applied,
            "findings": plan["counts"],
        }
        conn.execute("""CREATE TABLE IF NOT EXISTS reconciliation_receipts (
                      plan_id TEXT PRIMARY KEY, receipt TEXT NOT NULL)""")
        conn.execute(
            "INSERT INTO reconciliation_receipts VALUES (?, ?)",
            (plan["plan_id"], json.dumps(receipt)),
        )
        return receipt


def reconcile(
    database: Path,
    source: Path,
    *,
    conversation_id: str | None = None,
    node_id: str | None = None,
) -> list[Finding]:
    """Open SQLite read-only and report identifiers, fields and statuses."""
    if node_id is not None and conversation_id is None:
        raise ValueError("node_id requires conversation_id")
    with closing(
        sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True)
    ) as conn:
        conn.execute("BEGIN")
        return _reconcile(
            conn,
            _iter_archive(source, object_pairs_hook=_TrackedObject),
            selected_conversation=conversation_id,
            selected_node=node_id,
        )


def backfill_missing_source_fields(
    database: Path, source: Path, backup: Path, *, reviewed_plan: dict
) -> list[Finding]:
    """Apply a reviewed plan and return its completed field changes."""
    receipt = apply_reviewed_plan(database, source, backup, reviewed_plan)
    return [Finding(**entry) for entry in receipt["applied"]]


def main() -> None:
    """Print a JSON report without message bodies."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path)
    parser.add_argument("source", type=Path)
    parser.add_argument("--conversation")
    parser.add_argument("--node")
    args = parser.parse_args()
    if args.node and not args.conversation:
        parser.error("--node requires --conversation")
    findings = reconcile(
        args.database, args.source, conversation_id=args.conversation, node_id=args.node
    )
    print(
        json.dumps(
            {
                "counts": Counter(finding.status for finding in findings),
                "findings": [asdict(finding) for finding in findings],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
