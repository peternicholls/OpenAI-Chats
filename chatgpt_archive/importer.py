"""Import ChatGPT conversation archives into the database."""

import json
import logging
import math
import re
import sqlite3
import zipfile
import zlib
from collections.abc import Callable
from dataclasses import asdict, dataclass
from pathlib import Path, PurePosixPath
from typing import Any, BinaryIO

from chatgpt_archive.db import init_db
from chatgpt_archive.models import Message, truncate_title

logger = logging.getLogger(__name__)
ProgressCallback = Callable[[int, int], None]


class ImportError(Exception):
    """Base exception for import errors."""


class InvalidArchiveError(ImportError):
    """Raised when the archive cannot be opened or has no usable payload."""


class InvalidJSONError(ImportError):
    """Raised when the conversation payload is invalid."""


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


@dataclass(frozen=True)
class _Conversation:
    openai_id: str
    title: str | None
    create_time: float | None
    update_time: float | None
    model_slug: str | None
    is_archived: bool | None
    messages: dict[str, Message]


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
            raise InvalidJSONError(f"Conflicting duplicate JSON key: {key!r}")
        result[key] = value
    return result


def _load_payload(stream: BinaryIO) -> list[Any]:
    try:
        data = json.loads(
            stream.read().decode("utf-8"), object_pairs_hook=_unique_object
        )
    except (UnicodeError, ValueError, RecursionError) as exc:
        raise InvalidJSONError(f"Failed to parse conversations.json: {exc}") from exc
    if not isinstance(data, list):
        raise InvalidJSONError(f"Expected JSON array, got {type(data).__name__}")
    return data


def load_conversations_json(conversations_file: Path) -> list[Any]:
    """Read a JSON conversation array from an extracted export."""
    try:
        with conversations_file.open("rb") as stream:
            return _load_payload(stream)
    except OSError as exc:
        raise InvalidJSONError(f"Cannot read conversations.json: {exc}") from exc


def _is_conversation_member(member: zipfile.ZipInfo) -> bool:
    path = PurePosixPath(member.filename)
    return (
        not member.is_dir()
        and not path.is_absolute()
        and ".." not in path.parts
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


def _read_archive(source: Path) -> list[Any]:
    try:
        if source.is_dir():
            candidates = [
                path
                for pattern in ("*.json", "*/*.json")
                for path in source.glob(pattern)
                if path.is_file() and _is_conversation_filename(path.name)
            ]
            names = _select_payloads(
                [path.relative_to(source).as_posix() for path in candidates]
            )
            records = []
            for name in names:
                path = source / name
                if not path.resolve().is_relative_to(source.resolve()):
                    raise InvalidArchiveError(
                        "Conversation file is outside the export folder"
                    )
                records.extend(load_conversations_json(path))
            return records
        with zipfile.ZipFile(source) as archive:
            candidates = [
                member
                for member in archive.infolist()
                if _is_conversation_member(member)
            ]
            names = _select_payloads([member.filename for member in candidates])
            records = []
            for name in names:
                with archive.open(name) as stream:
                    records.extend(_load_payload(stream))
            return records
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
    for node_id, node in mapping.items():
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
    )


def _normalize_archive(records: list[Any]) -> dict[str, _Conversation]:
    conversations: dict[str, _Conversation] = {}
    for index, record in enumerate(records, 1):
        if record == {}:
            logger.warning(
                "Skipping empty conversation placeholder at record %d", index
            )
            continue
        try:
            chat = _normalize_conversation(record)
        except InvalidJSONError as exc:
            raise InvalidJSONError(f"Conversation record {index}: {exc}") from exc
        previous = conversations.get(chat.openai_id)
        if previous is not None and previous != chat:
            raise InvalidJSONError(
                f"Conflicting duplicate conversation ID: {chat.openai_id!r}"
            )
        if previous is None:
            conversations[chat.openai_id] = chat
    return conversations


def _merge_conversation(
    conn: sqlite3.Connection, chat: _Conversation
) -> tuple[int, int, bool, bool]:
    existing = conn.execute(
        "SELECT id, update_time FROM conversations WHERE openai_id = ?",
        (chat.openai_id,),
    ).fetchone()
    metadata_updated = False
    if existing is None:
        cursor = conn.execute(
            """INSERT INTO conversations (openai_id, title, create_time, update_time, model_slug, is_archived)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (
                chat.openai_id,
                chat.title or get_fallback_title(list(chat.messages.values())),
                chat.create_time,
                chat.update_time,
                chat.model_slug,
                int(bool(chat.is_archived)),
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
                   update_time = ?, model_slug = COALESCE(?, model_slug), is_archived = COALESCE(?, is_archived)
                   WHERE id = ?""",
                (
                    chat.title,
                    chat.create_time,
                    chat.update_time,
                    chat.model_slug,
                    chat.is_archived,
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
           content_type, create_time, weight, is_hidden) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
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
            )
            for msg in new_messages
        ),
    )
    return conv_id, len(new_messages), existing is None, metadata_updated


def insert_conversation(
    conn: sqlite3.Connection, conv_data: dict[str, Any]
) -> tuple[int, int]:
    """Merge one conversation in the caller's transaction."""
    conv_id, messages_added, _, _ = _merge_conversation(
        conn, _normalize_conversation(conv_data)
    )
    return conv_id, messages_added


def refresh_archive(
    source: Path,
    db_path: Path | None = None,
    progress_callback: ProgressCallback | None = None,
) -> ImportResult:
    """Apply and report the committed delta from a local ZIP or extracted export."""
    records = _read_archive(Path(source))
    conversations = _normalize_archive(records)
    processed = len(records)
    del records
    added = updated = unchanged = messages_added = 0
    try:
        conn = init_db(db_path)
        try:
            with conn:
                # Serialize ID checks and inserts across refreshes of the same archive.
                conn.execute("BEGIN IMMEDIATE")
                for index, chat in enumerate(conversations.values(), 1):
                    _, count, is_new, metadata_updated = _merge_conversation(conn, chat)
                    messages_added += count
                    if is_new:
                        added += 1
                    elif metadata_updated or count:
                        updated += 1
                    else:
                        unchanged += 1
                    if progress_callback is not None:
                        progress_callback(index, len(conversations))
        finally:
            conn.close()
    except (OSError, sqlite3.Error) as exc:
        raise ImportError(f"Could not save archive refresh: {exc}") from exc
    return ImportResult(
        processed, ImportDelta(added, updated, unchanged, messages_added)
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
