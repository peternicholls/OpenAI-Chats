"""Core media filesystem helpers shared by CLI and API layers."""

import json
import logging
import os
import re
import shutil
import sqlite3
import stat
import tempfile
import zipfile
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING, Any

from chatgpt_archive.db import get_db_path

if TYPE_CHECKING:
    from chatgpt_archive.export_members import ExportMember
    from chatgpt_archive.models import SourceRevision

logger = logging.getLogger(__name__)


def get_archive_media_dir(
    db_path: Path | None = None, configured_dir: str | Path | None = None
) -> Path:
    """Resolve the archive media directory from env, config, or DB location."""
    env_path = os.environ.get("CHATGPT_ARCHIVE_DIR")
    if env_path:
        return Path(env_path).expanduser()

    if configured_dir:
        return Path(configured_dir).expanduser()

    resolved_db_path = db_path.expanduser() if db_path is not None else get_db_path()
    return resolved_db_path.parent / "media"


def persist_archive_media(source_dir: Path, destination_dir: Path | None = None) -> Path:
    """Merge extracted archive files into the permanent media directory."""
    source_dir = Path(source_dir).expanduser().resolve()
    destination_dir = (destination_dir or get_archive_media_dir()).expanduser().resolve()

    if source_dir == destination_dir:
        return destination_dir

    destination_dir.mkdir(parents=True, exist_ok=True)
    for source_path in source_dir.rglob("*"):
        relative_path = source_path.relative_to(source_dir)
        target_path = destination_dir / relative_path

        if source_path.is_dir():
            target_path.mkdir(parents=True, exist_ok=True)
            continue

        target_path.parent.mkdir(parents=True, exist_ok=True)
        if target_path.exists():
            continue

        try:
            os.link(source_path, target_path)
        except OSError:
            shutil.copy2(source_path, target_path)

    return destination_dir


# Inline images are copied by reference from the selected export, never by extracting it.
_IMAGE_NAME = re.compile(
    r"(file[-_][A-Za-z0-9]+)(?:-[^/]+)?\.(?:dat|webp|png|jpe?g|gif)", re.IGNORECASE
)


def imported_media_dir(db_path: Path | None = None) -> Path:
    """Writable, database-specific media cache beside the database."""
    path = db_path if db_path is not None else get_db_path()
    return path.with_name(path.name + ".media")


def raster_extension(data: bytes) -> str | None:
    """Identify supported raster signatures without relying on the filename."""
    if data.startswith(b"RIFF") and data[8:12] == b"WEBP":
        return "webp"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if data.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if data.startswith((b"GIF87a", b"GIF89a")):
        return "gif"
    return None


def _save_images(candidates, open_image, image_size, destination: Path) -> dict[str, int]:
    counts = {"copied": 0, "already_present": 0, "ambiguous": 0, "unsupported": 0}
    counts["ambiguous"] = sum(len(matches) != 1 for matches in candidates.values())
    unique = [(file_id, matches[0]) for file_id, matches in candidates.items() if len(matches) == 1]
    for file_id, entry in sorted(unique, key=lambda item: item[0]):
        target = destination / f"{file_id}-imported.dat"
        if target.exists():
            counts["already_present"] += 1
            continue
        with open_image(entry) as stream:
            header = stream.read(12)
            if raster_extension(header) is None:
                counts["unsupported"] += 1
                continue
            destination.mkdir(mode=0o700, parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(dir=destination) as temp:
                temp.write(header)
                shutil.copyfileobj(stream, temp, length=1024 * 1024)
                if temp.tell() != image_size(entry):
                    raise ValueError("Image size changed during import")
                temp.flush()
                try:
                    os.link(temp.name, target)
                except FileExistsError:
                    counts["already_present"] += 1
                else:
                    counts["copied"] += 1
    return counts


def import_referenced_images(source: Path, file_ids: set[str], destination: Path) -> dict[str, int]:
    """Copy unambiguous exact-ID raster images from a ZIP or extracted folder."""
    if not file_ids:
        return {}
    candidates = defaultdict(list)

    def collect(name: str, entry: object) -> None:
        match = _IMAGE_NAME.fullmatch(name)
        if match and match[1] in file_ids:
            candidates[match[1]].append(entry)

    if source.is_dir():
        for pattern in ("*", "*/*"):
            for path in sorted(source.glob(pattern)):
                if path.is_file() and path.resolve().is_relative_to(source.resolve()):
                    collect(path.name, path)
        counts = _save_images(
            candidates, lambda path: path.open("rb"), lambda path: path.stat().st_size, destination
        )
    else:
        with zipfile.ZipFile(source) as archive:
            for member in archive.infolist():
                path = PurePosixPath(member.filename)
                if (
                    not member.is_dir()
                    and not path.is_absolute()
                    and ".." not in path.parts
                    and len(path.parts) <= 2
                    and not stat.S_ISLNK(member.external_attr >> 16)
                ):
                    collect(path.name, member)
            counts = _save_images(candidates, archive.open, lambda entry: entry.file_size, destination)
    counts["missing"] = len(file_ids - candidates.keys())
    if any(counts[key] for key in ("missing", "ambiguous", "unsupported")):
        logger.warning("Image import incomplete: %s", counts)
    return counts



def import_snapshot_images(
    members: list[tuple[str, Path]], file_ids: set[str], destination: Path
) -> dict[str, int]:
    """Populate the legacy raster cache from validated snapshot members."""
    if not file_ids:
        return {}
    candidates = defaultdict(list)
    for name, staged in members:
        path = PurePosixPath(name)
        match = _IMAGE_NAME.fullmatch(path.name)
        if len(path.parts) <= 2 and match and match[1] in file_ids:
            candidates[match[1]].append(staged)
    counts = _save_images(candidates, lambda path: path.open("rb"), lambda path: path.stat().st_size, destination)
    counts["missing"] = len(file_ids - candidates.keys())
    return counts



_FILE_ID = re.compile(r"file[-_][A-Za-z0-9]+")
_MEMBER_FILE_ID = re.compile(r"(file[-_][A-Za-z0-9]+)(?:-[^/]*)?\.[A-Za-z0-9]+")


def asset_member_id(name: str) -> str | None:
    match = _MEMBER_FILE_ID.fullmatch(name)
    return match[1] if match else None


def asset_pointer_id(payload: Any) -> str | None:
    if not isinstance(payload, dict):
        return None
    pointer = payload.get("asset_pointer")
    if isinstance(pointer, str) and pointer.startswith(("sediment://", "file-service://")):
        value = pointer.split("://", 1)[1]
        return value if _FILE_ID.fullmatch(value) else None
    return None


def asset_metadata_id(payload: Any) -> str | None:
    if isinstance(payload, dict):
        for key in ("file_id", "asset_id", "id"):
            value = payload.get(key)
            if isinstance(value, str) and _FILE_ID.fullmatch(value):
                return value
    return None


def _signature_type(header: bytes) -> str | None:
    raster = raster_extension(header)
    if raster:
        return "image/" + ("jpeg" if raster == "jpg" else raster)
    if header.startswith(b"%PDF-"):
        return "application/pdf"
    if header.startswith(b"RIFF") and header[8:12] == b"WAVE":
        return "audio/wav"
    if header.startswith((b"ID3", b"\xff\xfb", b"\xff\xf3", b"\xff\xf2")):
        return "audio/mpeg"
    if header[4:8] == b"ftyp":
        return "video/mp4"
    if header.startswith(b"OggS"):
        return "audio/ogg" if b"OpusHead" in header or b"vorbis" in header else "application/ogg"
    if header.startswith(b"fLaC"):
        return "audio/flac"
    if header.startswith(b"\x1a\x45\xdf\xa3") and b"webm" in header:
        return "video/webm"
    return None


def _display_name(name: Any) -> str | None:
    if not isinstance(name, str) or not name.strip():
        return None
    base = re.split(r"[/\\]", name)[-1].strip()
    return base if base and not re.search(r"[\x00-\x1f\x7f]", base) else None


def _asset_member_metadata(
    members: list["ExportMember"],
) -> tuple[dict[str, str], dict[str, dict]]:
    from chatgpt_archive.importer import ConflictingKeyError, _unique_object

    names: dict[str, str] = {}
    library: dict[str, dict] = {}
    for member in members:
        basename = PurePosixPath(member.name).name
        if member.status != "preserved" or member.staged is None or basename not in (
            "conversation_asset_file_names.json", "library_files.json",
        ):
            continue
        try:
            data = json.loads(member.staged.read_bytes(), object_pairs_hook=_unique_object)
        except (ValueError, UnicodeError, RecursionError, ConflictingKeyError):
            continue
        if basename == "conversation_asset_file_names.json" and isinstance(data, dict):
            names.update({key: name for key, value in data.items()
                          if (name := _display_name(value)) is not None})
        elif basename == "library_files.json":
            if isinstance(data, dict):
                data = data.get("files")
            if isinstance(data, list):
                for record in data:
                    key = asset_metadata_id(record)
                    if key:
                        library.setdefault(key, record)
    return names, library


def index_source_assets(
    conn: sqlite3.Connection, export_id: str, members: list["ExportMember"]
) -> None:
    """Index exact-ID asset candidates without making quarantine entries available."""
    names, library = _asset_member_metadata(members)
    matched = set()
    for member in members:
        basename = PurePosixPath(member.name).name
        asset_id = asset_member_id(basename)
        if asset_id is None:
            continue
        matched.add(asset_id)
        metadata = library.get(asset_id, {})
        name = names.get(member.name) or names.get(basename) or _display_name(
            metadata.get("original_name") or metadata.get("name") or metadata.get("file_name")
        )
        declared = metadata.get("mime_type")
        signature = None
        if member.status == "preserved" and member.staged is not None:
            with member.staged.open("rb") as stream:
                signature = _signature_type(stream.read(64))
        conn.execute(
            "INSERT OR IGNORE INTO source_asset_evidence VALUES (?, ?, ?, ?, ?, ?)",
            (export_id, asset_id, member.ordinal, name, signature,
             declared if isinstance(declared, str) else None),
        )
    for asset_id in library.keys() - matched:
        record = library[asset_id]
        declared = record.get("mime_type")
        conn.execute(
            "INSERT OR IGNORE INTO source_asset_evidence VALUES (?, ?, -1, ?, NULL, ?)",
            (export_id, asset_id, _display_name(record.get("original_name") or record.get("name") or record.get("file_name")),
             declared if isinstance(declared, str) else None),
        )


def index_source_asset_refs(
    conn: sqlite3.Connection, revision: "SourceRevision", record: dict[str, Any]
) -> None:
    """Retain each ordered source reference, including repeated and missing assets."""
    mapping = record.get("mapping", {})
    rows = []
    for node_id, node in mapping.items():
        message = (node or {}).get("message")
        if not message:
            continue
        metadata = message.get("metadata", {})
        content = message.get("content", {})
        parts = content.get("parts") or [content]
        references = [asset_pointer_id(part) for part in parts]
        for key in ("attachments", "content_references", "citations"):
            values = metadata.get(key)
            if isinstance(values, list):
                references.extend(
                    asset_metadata_id(value) or asset_metadata_id(value.get("metadata"))
                    for value in values if isinstance(value, dict)
                )
        rows.extend(
            (revision.conversation_id, revision.digest, node_id, position, asset_id)
            for position, asset_id in enumerate(references) if asset_id
        )
    conn.executemany("INSERT OR IGNORE INTO source_asset_refs VALUES (?, ?, ?, ?, ?)", rows)


@dataclass(frozen=True)
class SourceAsset:
    state: str
    original_name: str | None = None
    mime_type: str | None = None
    signature_mime: str | None = None
    storage_path: str | None = None
    size: int | None = None
    digest: str | None = None


def _resolve_source_asset(rows: list[sqlite3.Row]) -> SourceAsset:
    valid = [row for row in rows if row["status"] == "preserved" and row["storage_path"]]
    names = {row["original_name"] for row in rows if row["original_name"]}
    name = next(iter(names)) if len(names) == 1 else None
    mime = next((row["declared_mime"] for row in rows if row["declared_mime"]), None)
    if len({row["digest"] for row in valid}) > 1 or any(row["status"] == "duplicate_path" for row in rows):
        return SourceAsset("conflicting", name, mime)
    if valid:
        row = valid[0]
        return SourceAsset(
            "available", name, row["signature_mime"] or mime or row["mime_type"],
            row["signature_mime"], row["storage_path"], row["size"], row["digest"],
        )
    state = "quarantined" if any(row["status"] not in (None, "unreadable") for row in rows) else "missing"
    return SourceAsset(state, name, mime)


def get_source_assets(
    conn: sqlite3.Connection, conversation_id: str, revision: str, node_id: str
) -> dict[str, SourceAsset]:
    """Resolve only assets associated with the exact message revision."""
    evidence = defaultdict(list)
    for row in conn.execute(
        """SELECT DISTINCT r.asset_id, e.original_name, e.signature_mime, e.declared_mime,
                  m.status, m.storage_path, m.size, m.digest, m.mime_type
           FROM source_asset_refs r
           JOIN source_revision_membership p
             ON r.conversation_id = p.conversation_id AND r.revision = p.revision
           JOIN source_exports s ON s.identity = p.export_id AND s.status = 'complete'
           LEFT JOIN source_asset_evidence e ON e.export_id = p.export_id AND e.asset_id = r.asset_id
           LEFT JOIN export_members m ON m.export_id = e.export_id AND m.ordinal = e.ordinal
           WHERE r.conversation_id = ? AND r.revision = ? AND r.node_id = ?
           ORDER BY r.asset_id, m.name, p.export_id""",
        (conversation_id, revision, node_id),
    ):
        evidence[row["asset_id"]].append(row)
    return {asset_id: _resolve_source_asset(rows) for asset_id, rows in evidence.items()}


def source_asset_path(database: Path, asset: SourceAsset) -> Path | None:
    """Resolve a preserved regular file inside the member store."""
    if asset.state != "available" or asset.storage_path is None:
        return None
    from chatgpt_archive.export_members import source_store

    allowed = source_store(database).resolve() / "members"
    path = database.parent / asset.storage_path
    if path.is_symlink() or path.resolve().parent != allowed or not path.is_file():
        return None
    return path
