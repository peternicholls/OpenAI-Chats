"""Import ChatGPT conversation archives into the database."""

import json
import logging
import math
import re
import sqlite3
import stat
import zipfile
import zlib
from collections import Counter, defaultdict
from collections.abc import Callable, Iterator
from contextlib import closing
from dataclasses import asdict, dataclass, replace
from pathlib import Path, PurePosixPath
from typing import Any, BinaryIO

from chatgpt_archive.auxiliary import index_auxiliary_records, member_corpus
from chatgpt_archive.conversation_path import project_path
from chatgpt_archive.db import ensure_source_evidence_fields, get_db_path, init_db
from chatgpt_archive.export_members import (
    ExportMember,
    export_identity,
    import_workspace,
    publish_member,
    safe_member_name,
    snapshot_members,
    source_store,
)
from chatgpt_archive.media import (
    asset_pointer_id,
    import_snapshot_images,
    imported_media_dir,
    index_source_asset_refs,
    index_source_assets,
)
from chatgpt_archive.models import Message, SourceRevision, truncate_title

logger = logging.getLogger(__name__)
ProgressCallback = Callable[[int, int], None]
ObjectPairsHook = Callable[[list[tuple[str, Any]]], dict[str, Any]]


class ImportError(Exception):
    """Base exception for import errors."""


class InvalidArchiveError(ImportError):
    """Raised when the archive cannot be opened or has no usable payload."""


class InvalidJSONError(ImportError):
    """Raised when the conversation payload is invalid."""


class ConflictingKeyError(InvalidJSONError):
    """Raised when two distinct values use the same JSON key."""


@dataclass(frozen=True)
class ImportDelta:
    conversations_added: int
    conversations_updated: int
    conversations_unchanged: int
    messages_added: int

    @property
    def no_changes(self) -> bool:
        return not (
            self.conversations_added
            or self.conversations_updated
            or self.messages_added
        )

    def as_dict(self) -> dict[str, int | bool]:
        return {**asdict(self), "no_changes": self.no_changes}


@dataclass(frozen=True)
class ImportResult:
    conversations_processed: int
    delta: ImportDelta
    media: dict[str, int] | None = None
    fidelity: dict[str, Any] | None = None


@dataclass(frozen=True)
class _Conversation:
    openai_id: str
    title: str | None
    create_time: float | None
    update_time: float | None
    model_slug: str | None
    is_archived: bool | None
    messages: dict[str, Message]
    current_node: str | None


def find_conversations_file(archive_dir: Path) -> Path:
    """Find the single supported conversation file in an extracted export."""
    candidates = [
        path
        for path in (
            archive_dir / "conversations.json",
            *archive_dir.glob("*/conversations.json"),
        )
        if path.is_file()
    ]
    if not candidates:
        raise InvalidArchiveError(f"conversations.json not found in {archive_dir}")
    if len(candidates) != 1:
        raise InvalidArchiveError("Export has multiple conversations.json files")
    candidate = candidates[0]
    if not candidate.resolve().is_relative_to(archive_dir.resolve()):
        raise InvalidArchiveError("Conversation file is outside the export folder")
    return candidate


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result and (
            type(result[key]) is not type(value) or result[key] != value
        ):
            raise ConflictingKeyError(f"Conflicting duplicate JSON key: {key!r}")
        result[key] = value
    return result


def _load_payload(
    stream: BinaryIO, object_pairs_hook: ObjectPairsHook = _unique_object
) -> list[Any]:
    try:
        data = json.loads(
            stream.read().decode("utf-8"), object_pairs_hook=object_pairs_hook
        )
    except (UnicodeError, ValueError, RecursionError) as exc:
        raise InvalidJSONError(f"Failed to parse conversations.json: {exc}") from exc
    if not isinstance(data, list):
        raise InvalidJSONError(f"Expected JSON array, got {type(data).__name__}")
    return data


def load_conversations_json(
    conversations_file: Path, *, object_pairs_hook: ObjectPairsHook = _unique_object
) -> list[Any]:
    """Read a JSON conversation array from an extracted export."""
    try:
        with conversations_file.open("rb") as stream:
            return _load_payload(stream, object_pairs_hook)
    except OSError as exc:
        raise InvalidJSONError(f"Cannot read conversations.json: {exc}") from exc


def _is_conversation_member(member: zipfile.ZipInfo) -> bool:
    path = PurePosixPath(member.filename)
    return (
        not member.is_dir()
        and safe_member_name(member.orig_filename)
        and stat.S_IFMT(member.external_attr >> 16) in (0, stat.S_IFREG)
        and _is_conversation_filename(path.name)
        and len(path.parts) <= 2
    )


def _is_conversation_filename(name: str) -> bool:
    return (
        name == "conversations.json"
        or re.fullmatch(r"conversations-[0-9]+\.json", name) is not None
    )


def _select_payloads(names: list[str]) -> list[str]:
    paths = [PurePosixPath(name) for name in names]
    if not paths:
        raise InvalidArchiveError(
            "conversations.json not found (or numbered conversation files)"
        )
    if len({path.parent for path in paths}) != 1 or len(set(names)) != len(names):
        raise InvalidArchiveError("Export has multiple conversation payloads")
    single = [path for path in paths if path.name == "conversations.json"]
    if single:
        if len(paths) != 1:
            raise InvalidArchiveError(
                "Export mixes conversations.json and numbered conversation files"
            )
        return names
    ordered = sorted(paths, key=lambda path: int(path.stem.split("-")[1]))
    indices = [int(path.stem.split("-")[1]) for path in ordered]
    if indices != list(range(len(indices))):
        raise InvalidArchiveError(
            "Numbered conversation files must be consecutive starting at zero"
        )
    return [str(path) for path in ordered]


def _read_archive(
    source: Path, *, object_pairs_hook: ObjectPairsHook = _unique_object
) -> list[Any]:
    return [record for _, record in _iter_archive(source, object_pairs_hook=object_pairs_hook)]


def _iter_archive(
    source: Path, *, object_pairs_hook: ObjectPairsHook = _unique_object
) -> Iterator[tuple[str, Any]]:
    """Read one export member at a time and retain its name as provenance."""
    try:
        if source.is_symlink():
            raise InvalidArchiveError("Conversation export source is a symbolic link")
        if source.is_dir():
            candidates = [
                path
                for pattern in ("*.json", "*/*.json")
                for path in source.glob(pattern)
                if not path.is_symlink() and not path.parent.is_symlink()
                and path.is_file() and _is_conversation_filename(path.name)
            ]
            names = _select_payloads(
                [path.relative_to(source).as_posix() for path in candidates]
            )
            for name in names:
                path = source / name
                if not path.resolve().is_relative_to(source.resolve()):
                    raise InvalidArchiveError(
                        "Conversation file is outside the export folder"
                    )
                for record in load_conversations_json(path, object_pairs_hook=object_pairs_hook):
                    yield name, record
            return
        with zipfile.ZipFile(source) as archive:
            candidates = [
                member
                for member in archive.infolist()
                if _is_conversation_member(member)
            ]
            names = _select_payloads([member.filename for member in candidates])
            for name in names:
                with archive.open(name) as stream:
                    for record in _load_payload(stream, object_pairs_hook):
                        yield name, record
    except (OSError, zipfile.BadZipFile, EOFError, RuntimeError, zlib.error) as exc:
        raise InvalidArchiveError(f"Cannot read archive export: {exc}") from exc


def _object(value: Any, field: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise InvalidJSONError(f"{field} must be an object")
    return value


def _text(value: Any, field: str) -> str | None:
    if value is not None:
        if not isinstance(value, str):
            raise InvalidJSONError(f"{field} must be a string")
        try:
            value.encode("utf-8")
        except UnicodeError as exc:
            raise InvalidJSONError(f"{field} must be valid UTF-8 text") from exc
    return value


def _number(value: Any, field: str) -> float | None:
    if value is None or value == {}:
        return None
    if type(value) in (int, float):
        try:
            number = float(value)
            if math.isfinite(number):
                return number
        except OverflowError as exc:
            raise InvalidJSONError(f"{field} must be a finite number") from exc
    raise InvalidJSONError(f"{field} must be a finite number")


def _flag(value: Any, field: str) -> bool | None:
    if value is not None and not isinstance(value, bool):
        raise InvalidJSONError(f"{field} must be a boolean")
    return value


def extract_messages_from_mapping(
    mapping: dict[str, Any], conversation_db_id: int | None
) -> list[Message]:
    """Normalize message nodes, skipping structural nodes without a message."""
    messages = []
    for source_order, (node_id, node) in enumerate(mapping.items()):
        if not _text(node_id, "message identifier") or not node_id.strip():
            raise InvalidJSONError("Message node is missing an identifier")
        if node is None:
            continue
        node_data = _object(node, "mapping node")
        value = node_data.get("message")
        if value is None:
            continue
        message = _object(value, "message")
        author = _object(message.get("author", {}), "message author")
        role = author.get("role", "user")
        if role not in ("user", "assistant", "system", "tool"):
            raise InvalidJSONError(f"Unsupported author role for message {node_id!r}")
        content = _object(message.get("content", {}), "message content")
        parts = content.get("parts")
        if parts is not None and not isinstance(parts, list):
            raise InvalidJSONError("Message content parts must be an array")
        text_parts = [str(part) for part in parts or [] if part is not None]
        metadata = _object(message.get("metadata", {}), "message metadata")
        weight = _number(message.get("weight"), "message weight")
        messages.append(
            Message(
                openai_id=node_id,
                conversation_id=conversation_db_id,
                parent_id=_text(node_data.get("parent"), "message parent"),
                author_role=role,
                content=_text(
                    "\n".join(text_parts) if text_parts else None, "message text"
                ),
                content_type=_text(content.get("content_type"), "message content type")
                or "text",
                create_time=_number(message.get("create_time"), "message create time"),
                weight=1.0 if weight is None else weight,
                metadata=metadata,
                source_payload={
                    "version": 1,
                    "source_order": source_order,
                    "content": content,
                },
                is_hidden=bool(
                    _flag(
                        metadata.get("is_visually_hidden_from_conversation"),
                        "message visibility",
                    )
                ),
            )
        )
    return messages


def get_fallback_title(messages: list[Message]) -> str:
    """Return the first user message preview for an untitled conversation."""
    for msg in messages:
        if msg.author_role == "user" and msg.content:
            return truncate_title(msg.content)
    return "[Untitled]"


def _normalize_conversation(value: Any) -> _Conversation:
    record = _object(value, "conversation")
    openai_id = _text(
        record.get("id") or record.get("conversation_id"), "conversation identifier"
    )
    if not openai_id or not openai_id.strip():
        raise InvalidJSONError("Conversation missing ID field")
    mapping = _object(record.get("mapping", {}), "conversation mapping")
    messages = extract_messages_from_mapping(mapping, None)
    return _Conversation(
        openai_id=openai_id,
        title=_text(record.get("title"), "conversation title"),
        create_time=_number(record.get("create_time"), "conversation create time"),
        update_time=_number(record.get("update_time"), "conversation update time"),
        model_slug=_text(record.get("default_model_slug"), "conversation model"),
        is_archived=_flag(record.get("is_archived"), "conversation archived flag"),
        messages={msg.openai_id: msg for msg in messages},
        current_node=_text(record.get("current_node"), "current node"),
    )


class _ImportObject(dict):
    """Keep the JSON object usable for reporting while marking ambiguous evidence."""

    def __init__(self, pairs: list[tuple[str, Any]]):
        super().__init__()
        self.duplicate_count = 0
        self.conflicting = False
        self.duplicate_ids: set[str] = set()
        for key, value in pairs:
            if key in self:
                self.duplicate_count += 1
                if key in ("id", "conversation_id") and isinstance(value, str):
                    self.duplicate_ids.add(value)
                if type(self[key]) is not type(value) or self[key] != value:
                    self.conflicting = True
            else:
                self[key] = value
            self.conflicting |= _conflicting_value(value)


def _conflicting_value(value: Any) -> bool:
    if isinstance(value, _ImportObject):
        return value.conflicting
    if isinstance(value, list):
        return any(map(_conflicting_value, value))
    return False


@dataclass(frozen=True)
class _PreparedRecord:
    ordinal: int
    index: int
    conversation_id: str
    digest: str
    offset: int


def _prepare_source(
    members: list[ExportMember], spool: BinaryIO,
) -> tuple[list[_PreparedRecord], dict[str, str], Counter]:
    candidates = {
        member.name: member for member in members
        if len(PurePosixPath(member.name).parts) <= 2
        and _is_conversation_filename(PurePosixPath(member.name).name)
        and member.status in ("preserved", "unreadable")
    }
    findings: Counter = Counter()
    withheld = {
        member.name for member in members if member.status not in ("preserved", "unreadable")
        and len(PurePosixPath(member.name).parts) <= 2
        and _is_conversation_filename(PurePosixPath(member.name).name)
        and safe_member_name(member.name)
    }
    findings["unusable_conversation_members"] = len(withheld)
    names = _select_payloads(list(candidates.keys() | withheld))
    records = []
    variants: dict[str, set[str]] = defaultdict(set)
    ambiguous_ids = set()

    def track_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        record = _ImportObject(pairs)
        findings["duplicate_keys"] += record.duplicate_count
        return record

    for name in names:
        if name in withheld:
            continue
        member = candidates[name]
        if member.staged is None:
            raise InvalidArchiveError(f"Cannot read conversation member (CRC or unsupported compression): {name!r}")
        payload = load_conversations_json(member.staged, object_pairs_hook=track_keys)
        for index, record in enumerate(payload):
            findings["records_processed"] += 1
            if _conflicting_value(record):
                members[member.ordinal] = replace(member, status="ambiguous_json")
                findings["ambiguous_records"] += 1
                if isinstance(record, _ImportObject):
                    ambiguous_ids.update(record.duplicate_ids)
                    ambiguous_ids.update(
                        value for key in ("id", "conversation_id")
                        if isinstance((value := record.get(key)), str)
                    )
                continue
            if record == {}:
                findings["empty_records"] += 1
                logger.warning("Skipping empty conversation placeholder at record %d", findings["records_processed"])
                continue
            try:
                chat = _normalize_conversation(record)
            except InvalidJSONError as exc:
                raise InvalidJSONError(f"Conversation record {findings['records_processed']}: {exc}") from exc
            revision = SourceRevision.from_record(chat.openai_id, record)
            if variants[chat.openai_id]:
                findings["duplicate_conversation_ids"] += 1
            variants[chat.openai_id].add(revision.digest)
            findings.update(project_path(record).diagnostics)
            records.append(_PreparedRecord(member.ordinal, index, chat.openai_id, revision.digest, spool.tell()))
            spool.write(revision.record_json.encode("ascii") + b"\n")
    projectable = {
        key: next(iter(revisions)) for key, revisions in variants.items()
        if len(revisions) == 1 and key not in ambiguous_ids
    }
    findings["ambiguous_conversations"] = len(variants.keys() | ambiguous_ids) - len(projectable)
    return records, projectable, findings


def _preserve_revision(
    conn: sqlite3.Connection, export_id: str, ordinal: int, index: int, revision: SourceRevision
) -> tuple[int, int]:
    previous = conn.execute(
        "SELECT 1 FROM source_revisions WHERE conversation_id = ? LIMIT 1",
        (revision.conversation_id,),
    ).fetchone()
    added = conn.execute(
        "INSERT OR IGNORE INTO source_revisions VALUES (?, ?, ?, ?)",
        (revision.conversation_id, revision.digest, revision.canonical_version, revision.record_json),
    ).rowcount
    conn.execute(
        "INSERT OR IGNORE INTO source_revision_membership VALUES (?, ?, ?, ?, ?)",
        (export_id, ordinal, index, revision.conversation_id, revision.digest),
    )
    return added, int(bool(added and previous))


def _merge_conversation(
    conn: sqlite3.Connection, chat: _Conversation, revision: str | None = None
) -> tuple[int, int, bool, bool]:
    existing = conn.execute(
        "SELECT id, update_time FROM conversations WHERE openai_id = ?",
        (chat.openai_id,),
    ).fetchone()
    metadata_updated = False
    if existing is None:
        cursor = conn.execute(
            """INSERT INTO conversations (openai_id, title, create_time, update_time, model_slug, is_archived, source_current_node, source_revision)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                chat.openai_id,
                chat.title or get_fallback_title(list(chat.messages.values())),
                chat.create_time,
                chat.update_time,
                chat.model_slug,
                int(bool(chat.is_archived)),
                chat.current_node,
                revision,
            ),
        )
        if cursor.lastrowid is None:
            raise sqlite3.OperationalError("Failed to get conversation ID after insert")
        conv_id = cursor.lastrowid
        existing_ids: set[str] = set()
    else:
        conv_id, stored_time = existing
        if chat.update_time is not None and (
            stored_time is None or chat.update_time > stored_time
        ):
            conn.execute(
                """UPDATE conversations SET title = COALESCE(?, title), create_time = COALESCE(?, create_time),
                   update_time = ?, model_slug = COALESCE(?, model_slug), is_archived = COALESCE(?, is_archived),
                   source_current_node = ?, source_revision = ?
                   WHERE id = ?""",
                (
                    chat.title,
                    chat.create_time,
                    chat.update_time,
                    chat.model_slug,
                    chat.is_archived,
                    chat.current_node,
                    revision,
                    conv_id,
                ),
            )
            metadata_updated = True
        existing_ids = {
            row[0]
            for row in conn.execute(
                "SELECT openai_id FROM messages WHERE conversation_id = ?", (conv_id,)
            )
        }

    new_messages = [
        msg for key, msg in chat.messages.items() if key not in existing_ids
    ]
    conn.executemany(
        """INSERT INTO messages (conversation_id, openai_id, parent_id, author_role, content,
           content_type, create_time, weight, is_hidden, metadata, source_payload)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            (
                conv_id,
                msg.openai_id,
                msg.parent_id,
                msg.author_role,
                msg.content,
                msg.content_type,
                msg.create_time,
                msg.weight,
                int(msg.is_hidden),
                json.dumps(msg.metadata),
                json.dumps(msg.source_payload),
            )
            for msg in new_messages
        ),
    )
    return conv_id, len(new_messages), existing is None, metadata_updated


def insert_conversation(
    conn: sqlite3.Connection, conv_data: dict[str, Any]
) -> tuple[int, int]:
    """Merge one conversation in the caller's transaction."""
    if not conn.in_transaction:
        conn.execute("BEGIN IMMEDIATE")
    ensure_source_evidence_fields(conn)
    conv_id, messages_added, _, _ = _merge_conversation(
        conn, _normalize_conversation(conv_data)
    )
    return conv_id, messages_added


def _commit_snapshot(
    conn: sqlite3.Connection,
    database: Path,
    export_id: str,
    members: list[ExportMember],
    records: list[_PreparedRecord],
    conversations: dict[str, str],
    spool: BinaryIO,
    findings: Counter,
    progress_callback: ProgressCallback | None,
    resume: str | None,
) -> tuple[ImportDelta, set[str]]:
    with conn:
        previous = conn.execute(
            "SELECT status FROM source_exports WHERE identity = ?", (export_id,)
        ).fetchone()
        if resume is not None and previous is None:
            raise InvalidArchiveError("No checkpoint for the requested source identity")
        conn.execute(
            "INSERT OR IGNORE INTO source_exports (identity, manifest_version, status) VALUES (?, 1, 'processing')",
            (export_id,),
        )
    added = updated = unchanged = messages_added = 0
    merged: set[str] = set()
    image_ids: set[str] = set()
    try:
        for member in members:
            with conn:
                publish_member(conn, database, export_id, member)
        with conn:
            conn.execute("BEGIN IMMEDIATE")
            index_source_assets(conn, export_id, members)
            findings["auxiliary_records"], findings["auxiliary_added"] = index_auxiliary_records(
                conn, export_id, members
            )
            for entry in records:
                spool.seek(entry.offset)
                record_json = spool.readline().decode("ascii").rstrip("\n")
                revision = SourceRevision(entry.conversation_id, entry.digest, record_json)
                new, conflict = _preserve_revision(conn, export_id, entry.ordinal, entry.index, revision)
                record = json.loads(record_json)
                index_source_asset_refs(conn, revision, record)
                findings["revisions_added"] += new
                findings["conflicting_revisions"] += conflict
                if conversations.get(entry.conversation_id) != entry.digest or entry.conversation_id in merged:
                    continue
                chat = _normalize_conversation(record)
                _, count, is_new, metadata_updated = _merge_conversation(conn, chat, entry.digest)
                merged.add(entry.conversation_id)
                for message in chat.messages.values():
                    for part in (message.source_payload or {}).get("content", {}).get("parts") or []:
                        if isinstance(part, dict) and part.get("content_type") == "image_asset_pointer":
                            asset_id = asset_pointer_id(part)
                            if asset_id:
                                image_ids.add(asset_id)
                messages_added += count
                if is_new:
                    added += 1
                elif metadata_updated or count:
                    updated += 1
                else:
                    unchanged += 1
                if progress_callback is not None:
                    progress_callback(len(merged), len(conversations))
            conn.execute(
                "UPDATE source_exports SET status = 'complete', receipt = ? WHERE identity = ?",
                (json.dumps(dict(findings)), export_id),
            )
    except BaseException:
        with conn:
            conn.execute(
                "UPDATE source_exports SET status = 'interrupted' WHERE identity = ? AND status != 'complete'",
                (export_id,),
            )
        raise
    return ImportDelta(added, updated, unchanged, messages_added), image_ids


def refresh_archive(
    source: Path,
    db_path: Path | None = None,
    progress_callback: ProgressCallback | None = None,
    *,
    member_progress: ProgressCallback | None = None,
    resume: str | None = None,
) -> ImportResult:
    """Preserve the local export, then apply its permitted incremental projection."""
    source = Path(source).expanduser().absolute()
    database = (db_path or get_db_path()).expanduser().resolve()
    database.parent.mkdir(parents=True, exist_ok=True)
    media_dir = imported_media_dir(database)
    try:
        with import_workspace(database) as stage:
            excluded = {
                database, database.with_name(database.name + "-wal"),
                database.with_name(database.name + "-shm"), database.with_name(database.name + "-journal"),
                media_dir, source_store(database), stage,
            }
            members = snapshot_members(source, stage, excluded, member_progress)
            identity = export_identity(members)
            if resume is not None and identity != resume:
                raise InvalidArchiveError("Export does not match the checkpoint source identity")
            with (stage / "records.ndjson").open("w+b") as spool:
                records, conversations, findings = _prepare_source(members, spool)
                findings.update({
                    "members": len(members),
                    "revisions_added": 0,
                    "conflicting_revisions": 0,
                    "quarantined": sum(member.status != "preserved" for member in members),
                    "unsupported": sum(
                        member.status == "preserved" and not _is_conversation_filename(PurePosixPath(member.name).name)
                        and member_corpus(member.name) is None
                        and PurePosixPath(member.name).name not in ("conversation_asset_file_names.json", "export_manifest.json")
                        and not (member.mime_type or "").startswith("image/")
                        for member in members
                    ),
                })
                with closing(init_db(database)) as conn:
                    delta, file_ids = _commit_snapshot(
                        conn, database, identity, members, records, conversations, spool, findings,
                        progress_callback, resume,
                    )
            try:
                media_report = import_snapshot_images(
                    [(member.name, member.staged) for member in members
                     if member.status == "preserved" and member.staged is not None], file_ids, media_dir
                )
            except (OSError, ValueError, zipfile.BadZipFile, RuntimeError, zlib.error) as exc:
                logger.warning("Archive messages imported, but image discovery did not finish: %s", exc)
                media_report = {"discovery_failed": 1}
    except (zipfile.BadZipFile, EOFError, zlib.error) as exc:
        raise InvalidArchiveError(f"Cannot read archive export: {exc}") from exc
    except (OSError, sqlite3.Error) as exc:
        raise ImportError(f"Could not save archive refresh: {exc}") from exc

    return ImportResult(
        findings["records_processed"], delta, media_report,
        {"source_identity": identity, "duplicate_keys": 0, **findings},
    )


def import_archive(
    archive_dir: Path,
    db_path: Path | None = None,
    progress_callback: ProgressCallback | None = None,
    embed: bool = False,
    embed_model: str = "text-embedding-3-small",
) -> tuple[int, int]:
    """Import a local archive, preserving the legacy (processed, messages added) result."""
    result = refresh_archive(archive_dir, db_path, progress_callback)
    if embed:
        from chatgpt_archive.db import init_embeddings_schema
        from chatgpt_archive.embeddings import EmbeddingError, embed_messages

        conn = init_db(db_path)
        try:
            init_embeddings_schema(conn)
            embed_messages(conn, model=embed_model)
        except (EmbeddingError, sqlite3.Error):
            logger.exception(
                "Archive imported, but requested embedding generation failed"
            )
        finally:
            conn.close()
    return result.conversations_processed, result.delta.messages_added
