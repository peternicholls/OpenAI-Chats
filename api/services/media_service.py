"""Media parsing and filesystem lookup helpers for archive attachments."""

import ast
import mimetypes
import re
import sqlite3
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

from api.models.responses import Attachment
from api.services.settings_service import load_settings
from chatgpt_archive import db as db_module
from chatgpt_archive import media as archive_media
from chatgpt_archive.markdown_source import code_spans
from chatgpt_archive.transcript_markup import literal_blocks

ATTACHMENT_TOKEN_RE = re.compile(r"\[\[ATTACHMENT:([0-9]{1,9})\]\]")
RASTER_MIME_TYPES = {
    "webp": "image/webp",
    "png": "image/png",
    "jpg": "image/jpeg",
    "gif": "image/gif",
}


def attachment_token(index: int) -> str:
    """Return the placeholder token used to preserve attachment order."""
    return f"[[ATTACHMENT:{index}]]"


def get_archive_media_dir(settings: dict[str, Any] | None = None) -> Path:
    """Resolve the archive media directory from env, settings, or the DB path."""
    settings = settings if settings is not None else load_settings()
    configured = settings.get("archive_media_dir") if settings else None
    return archive_media.get_archive_media_dir(
        db_path=db_module.get_db_path(),
        configured_dir=str(configured) if configured else None,
    )


def persist_archive_media(source_dir: Path, destination_dir: Path | None = None) -> Path:
    """Merge extracted archive files into the permanent media directory."""
    return archive_media.persist_archive_media(
        source_dir,
        destination_dir=destination_dir or get_archive_media_dir(),
    )


def resolve_message_content(
    content: str | None, conversation_id: str
) -> tuple[str | None, list[Attachment]]:
    """Parse attachment pointers from a stored message string.

    Returns cleaned content plus resolved attachments. If the message does not
    contain any asset pointers, the original content is returned unchanged.
    """
    if not content or "asset_pointer" not in content:
        return content, []

    attachments: list[Attachment] = []
    rendered_lines: list[str] = []

    protected = iter(
        sorted(
            [*code_spans(content), *((block.start, block.end) for block in literal_blocks(content))]
        )
    )
    span = next(protected, None)
    offset = 0
    for raw_line in content.splitlines(keepends=True):
        end = offset + len(raw_line)
        while span and span[1] <= offset:
            span = next(protected, None)
        parsed = None if span and span[0] < end else _parse_asset_pointer_line(raw_line)
        offset = end
        if parsed is None:
            rendered_lines.append(raw_line)
            continue

        attachment = _build_attachment(parsed, conversation_id)
        attachments.append(attachment)
        separator = raw_line[len(raw_line.rstrip("\r\n")) :]
        rendered_lines.append(attachment_token(len(attachments) - 1) + separator)

    return "".join(rendered_lines), attachments


def resolve_conversation_media_path(conversation_id: str, file_id: str) -> Path | None:
    """Resolve a conversation-scoped media file from the archive."""
    archive_dir = get_archive_media_dir().expanduser().resolve()
    for subdir_name in ("image", "audio"):
        candidate_dir = archive_dir / conversation_id / subdir_name
        resolved = _find_first_prefix_match(candidate_dir, f"{file_id}-")
        if resolved is not None:
            return _ensure_relative_to_archive(resolved, archive_dir)
    return None


def resolve_root_media_path(file_id: str) -> Path | None:
    """Resolve a root-level archive file from the archive."""
    archive_dir = get_archive_media_dir().expanduser().resolve()
    for directory in (archive_dir, archive_media.imported_media_dir().resolve()):
        resolved = _find_first_prefix_match(directory, f"{file_id}-")
        if resolved is not None:
            return _ensure_relative_to_archive(resolved, directory)
    return None


def get_media_metadata(path: Path) -> tuple[str | None, str]:
    """Return detected MIME type and display filename for a stored media file."""
    mime_type = mimetypes.guess_type(path.name)[0]
    if path.suffix.lower() == ".dat":
        try:
            with path.open("rb") as stream:
                extension = archive_media.raster_extension(stream.read(12))
        except OSError:
            extension = None
        if extension:
            mime_type = RASTER_MIME_TYPES.get(extension, mime_type)

    return mime_type, _display_filename(path)


def build_root_content_disposition(path: Path) -> str:
    """Build a content disposition header for root-level file downloads."""
    filename = _display_filename(path).replace('"', "")
    return f'attachment; filename="{filename}"'


def _build_attachment(parsed: dict[str, Any], conversation_id: str) -> Attachment:
    pointer = str(parsed["asset_pointer"])
    metadata = parsed.get("metadata") if isinstance(parsed.get("metadata"), dict) else {}
    size_bytes = _as_int(parsed.get("size_bytes") or metadata.get("size_bytes"))
    width = _as_int(parsed.get("width") or metadata.get("width"))
    height = _as_int(parsed.get("height") or metadata.get("height"))

    if pointer.startswith("sediment://"):
        file_id = pointer.removeprefix("sediment://")
        path = resolve_conversation_media_path(conversation_id, file_id)
        url = f"/api/media/{conversation_id}/{file_id}"

        # Fallback: many sediment:// files live at the archive root rather
        # than inside a conversation subdirectory.
        if path is None:
            path = resolve_root_media_path(file_id)
            if path is not None:
                url = f"/api/media/root/{file_id}"

        attachment_type = "file"
        filename = file_id
        mime_type = None

        if path is not None:
            mime_type, filename = get_media_metadata(path)
            if mime_type and mime_type.startswith("image/"):
                attachment_type = "image"
            elif mime_type and mime_type.startswith("audio/"):
                attachment_type = "audio"

        return Attachment(
            type=attachment_type,
            url=url,
            filename=filename,
            mime_type=mime_type,
            width=width,
            height=height,
            size_bytes=size_bytes,
            found=path is not None,
        )

    file_id = pointer.removeprefix("file-service://")
    path = resolve_root_media_path(file_id)
    url = f"/api/media/root/{file_id}"
    attachment_type = "file"
    filename = file_id
    mime_type = None
    if path is not None:
        mime_type, filename = get_media_metadata(path)
        if mime_type and mime_type.startswith("image/"):
            attachment_type = "image"
        elif mime_type and mime_type.startswith("audio/"):
            attachment_type = "audio"

    return Attachment(
        type=attachment_type,
        url=url,
        filename=filename,
        mime_type=mime_type,
        width=width,
        height=height,
        size_bytes=size_bytes,
        found=path is not None,
    )


def _parse_asset_pointer_line(raw_line: str) -> dict[str, Any] | None:
    stripped = raw_line.strip()
    if "asset_pointer" not in stripped or not stripped.startswith("{"):
        return None

    try:
        parsed = ast.literal_eval(stripped)
    except (SyntaxError, ValueError):
        return None

    if not isinstance(parsed, dict):
        return None

    asset_pointer = parsed.get("asset_pointer")
    if not isinstance(asset_pointer, str):
        return None
    if not (asset_pointer.startswith("sediment://") or asset_pointer.startswith("file-service://")):
        return None

    return parsed


def _find_first_prefix_match(directory: Path, prefix: str) -> Path | None:
    if not directory.exists() or not directory.is_dir():
        return None

    # Strip trailing "-" for the contains-match used on hash-prefixed filenames
    bare_id = prefix.rstrip("-")

    matches = [
        entry
        for entry in directory.iterdir()
        if entry.is_file()
        and (
            entry.name.startswith(prefix)
            or entry.name == f"{bare_id}.dat"
            or f"#{bare_id}#" in entry.name
        )
    ]
    return matches[0].resolve() if len(matches) == 1 else None


def _ensure_relative_to_archive(path: Path, archive_dir: Path) -> Path:
    resolved = path.resolve()
    if not resolved.is_relative_to(archive_dir):
        raise ValueError("Resolved media path escaped archive directory")
    return resolved


def _display_filename(path: Path) -> str:
    name = path.name
    if path.parent == get_archive_media_dir().expanduser().resolve() and name.startswith("file-"):
        parts = name.split("-", 2)
        if len(parts) == 3:
            return parts[2]
    return name


def _as_int(value: Any) -> int | None:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, int):
        return value
    try:
        return int(value)
    except (TypeError, ValueError):
        return None



_ASSET_REASONS = {
    "missing": "File bytes are absent from this export.",
    "conflicting": "This file ID refers to conflicting export members.",
    "quarantined": "The source file was quarantined during import.",
    "unsupported": "The file signature does not match the archived media type.",
}


def source_attachment(
    kind: str, payload: dict[str, Any], assets: dict[str, archive_media.SourceAsset],
    conversation_id: str, revision: str, node_id: str,
) -> Attachment:
    """Describe an exact revision asset, including images whose bytes are unavailable."""
    source_id = archive_media.asset_pointer_id(payload) or archive_media.asset_metadata_id(payload) or ""
    asset = assets.get(source_id, archive_media.SourceAsset("missing"))
    state = asset.state
    path = archive_media.source_asset_path(db_module.get_db_path().resolve(), asset)
    if state == "available":
        if path is None:
            state = "missing"
        elif kind in ("image", "audio", "video") and not (asset.signature_mime or "").startswith(kind + "/"):
            state = "unsupported"
    name = asset.original_name or payload.get("name") or payload.get("file_name") or source_id
    return Attachment(
        type=kind,
        source_id=source_id,
        url="/api/media/source?" + urlencode({
            "conversation_id": conversation_id, "revision": revision, "node_id": node_id, "asset_id": source_id
        }) if state == "available" else None,
        found=state == "available",
        state=state,
        filename=name if isinstance(name, str) and name else "Attachment",
        original_name=asset.original_name,
        mime_type=asset.mime_type,
        size_bytes=asset.size,
        width=payload.get("width") if type(payload.get("width")) is int else None,
        height=payload.get("height") if type(payload.get("height")) is int else None,
        reason=_ASSET_REASONS.get(state),
    )


def resolve_source_media(
    conn: sqlite3.Connection, conversation_id: str, revision: str, node_id: str, asset_id: str
) -> tuple[Path, str, str, bool] | None:
    """Resolve a file only through an associated source node in an existing chat."""
    if not conn.execute("SELECT 1 FROM conversations WHERE openai_id = ?", (conversation_id,)).fetchone():
        return None
    asset = archive_media.get_source_assets(conn, conversation_id, revision, node_id).get(asset_id)
    if asset is None:
        return None
    path = archive_media.source_asset_path(db_module.get_db_path().resolve(), asset)
    if path is None:
        return None
    signature = asset.signature_mime or ""
    inline = signature.startswith(("image/", "audio/", "video/"))
    return path, signature if inline else "application/octet-stream", asset.original_name or asset_id, inline
