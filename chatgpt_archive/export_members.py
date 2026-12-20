"""Snapshot local export members without extracting untrusted paths."""

import fcntl
import hashlib
import json
import mimetypes
import os
import re
import shutil
import sqlite3
import stat
import tempfile
import zipfile
import zlib
from collections import Counter
from collections.abc import Callable, Iterator
from contextlib import closing, contextmanager
from dataclasses import dataclass, replace
from pathlib import Path
from typing import BinaryIO

from chatgpt_archive.media import raster_extension

CHUNK_SIZE = 1024 * 1024
MemberProgress = Callable[[int, int], None]


def safe_member_name(name: str) -> bool:
    """Accept a normalized, relative POSIX name without drive or control characters."""
    return (
        bool(name)
        and all(part not in ("", ".", "..") for part in name.split("/"))
        and not any(ord(char) < 32 or ord(char) == 127 for char in name)
        and "\\" not in name
        and re.match(r"^[A-Za-z]:", name) is None
    )


@dataclass(frozen=True)
class ExportMember:
    ordinal: int
    name: str
    status: str
    size: int | None = None
    digest: str | None = None
    mime_type: str | None = None
    staged: Path | None = None

    def manifest_entry(self) -> tuple[str, str, int | None, str | None]:
        return self.name, self.status, self.size, self.digest


def export_identity(members: list[ExportMember]) -> str:
    encoded = json.dumps(
        [1, [member.manifest_entry() for member in members]], separators=(",", ":")
    )
    return hashlib.sha256(encoded.encode("ascii")).hexdigest()


def source_store(database: Path) -> Path:
    return database.with_name(database.name + ".sources")


@contextmanager
def import_workspace(database: Path) -> Iterator[Path]:
    """Serialize writers and recover unpublished staging files after process exit."""
    root = source_store(database)
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    if root.is_symlink():
        raise OSError("Export source store must be a local directory")
    with (root / ".import.lock").open("ab") as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        for stale in root.glob(".stage-*"):
            if stale.is_dir() and not stale.is_symlink():
                shutil.rmtree(stale)
        with tempfile.TemporaryDirectory(prefix=".stage-", dir=root) as stage:
            yield Path(stage)


@contextmanager
def _open_directory_member(root: Path, path: Path) -> Iterator[BinaryIO]:
    """Open each path component without following links, even if it moved during scanning."""
    parts = path.relative_to(root).parts
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_DIRECTORY
    directory = os.open(root, flags)
    try:
        for part in parts[:-1]:
            child = os.open(part, flags, dir_fd=directory)
            os.close(directory)
            directory = child
        descriptor = os.open(
            parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory
        )
        with os.fdopen(descriptor, "rb") as stream:
            if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                raise OSError("Export member is no longer a regular file")
            yield stream
    finally:
        os.close(directory)


@contextmanager
def _open_regular(path: Path) -> Iterator[BinaryIO]:
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(descriptor, "rb") as stream:
        if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
            raise OSError("Export member is no longer a regular file")
        yield stream


def _directory_entries(
    source: Path, excluded: set[Path]
) -> list[tuple[str, Path, int, int]]:
    entries = []
    for base, dirs, files in os.walk(source, followlinks=False):
        root = Path(base)
        for name in sorted(dirs + files):
            path = root / name
            if path in excluded:
                if name in dirs:
                    dirs.remove(name)
                continue
            info = path.lstat()
            if not stat.S_ISDIR(info.st_mode):
                entries.append(
                    (
                        path.relative_to(source).as_posix(),
                        path,
                        info.st_mode,
                        info.st_size,
                    )
                )
    return sorted(entries)


def _stage(
    source: BinaryIO, path: Path, size: int | None = None
) -> tuple[str, int, bytes]:
    digest = hashlib.sha256()
    count = 0
    header = source.read(16)
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, "wb") as destination:
        block = header
        while block:
            digest.update(block)
            destination.write(block)
            count += len(block)
            block = source.read(CHUNK_SIZE)
        if size is not None and count != size:
            raise OSError("Export member size changed while reading")
        destination.flush()
        os.fsync(destination.fileno())
    return digest.hexdigest(), count, header


def _snapshot(
    entries: list[tuple[str, Path | zipfile.ZipInfo, int, int]],
    open_entry: Callable,
    staged_dir: Path,
    progress: MemberProgress | None,
) -> list[ExportMember]:
    duplicates = Counter(name for name, _, _, _ in entries)
    members = []
    for i, (name, entry, mode, size) in enumerate(entries):
        member = ExportMember(i, name, "preserved", size)
        if stat.S_ISLNK(mode):
            member = replace(member, status="symlink")
        elif stat.S_IFMT(mode) not in (0, stat.S_IFREG):
            member = replace(member, status="special")
        else:
            status = "preserved"
            if not safe_member_name(name):
                status = "unsafe_path"
            elif duplicates[name] > 1:
                status = "duplicate_path"
            path = staged_dir / str(i)
            try:
                with open_entry(entry) as stream:
                    digest, byte_count, header = _stage(stream, path, size)
            except (
                zipfile.BadZipFile,
                RuntimeError,
                NotImplementedError,
                EOFError,
                zlib.error,
            ):
                path.unlink(missing_ok=True)
                member = replace(member, status="unreadable")
            else:
                extension = raster_extension(header)
                mime = (
                    "image/" + ("jpeg" if extension == "jpg" else extension)
                    if extension
                    else mimetypes.guess_type(name)[0]
                )
                member = ExportMember(i, name, status, byte_count, digest, mime, path)
        members.append(member)
        if progress is not None:
            progress(i + 1, len(entries))
    return members


def snapshot_members(
    source: Path, staged_dir: Path, excluded: set[Path], progress: MemberProgress | None
) -> list[ExportMember]:
    """Stream files into an isolated snapshot and retain distinct ZIP entries."""
    if source.is_symlink():
        raise OSError("Export source is a symbolic link")
    if source.is_dir():
        return _snapshot(
            _directory_entries(source, excluded),
            lambda path: _open_directory_member(source, path),
            staged_dir,
            progress,
        )
    with zipfile.ZipFile(source) as archive:
        entries = sorted(
            (
                (item.orig_filename, item, item.external_attr >> 16, item.file_size)
                for item in archive.infolist()
                if not item.is_dir()
            ),
            key=lambda entry: entry[0],
        )
        return _snapshot(entries, archive.open, staged_dir, progress)


def _file_digest(path: Path) -> str:
    digest = hashlib.sha256()
    with _open_regular(path) as stream:
        for block in iter(lambda: stream.read(CHUNK_SIZE), b""):
            digest.update(block)
    return digest.hexdigest()


def publish_member(
    conn: sqlite3.Connection, database: Path, export_id: str, member: ExportMember
) -> None:
    """Commit a member checkpoint after publishing its bytes atomically."""
    storage_path = None
    if member.staged is not None:
        area = "members" if member.status == "preserved" else "quarantine"
        assert member.digest is not None
        target = source_store(database) / area / member.digest
        target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        try:
            os.link(member.staged, target)
        except FileExistsError:
            if _file_digest(target) != member.digest:
                raise OSError("Preserved export member failed digest verification")
        else:
            descriptor = os.open(target.parent, os.O_RDONLY | os.O_DIRECTORY)
            try:
                os.fsync(descriptor)
            finally:
                os.close(descriptor)
        storage_path = target.relative_to(database.parent).as_posix()
    conn.execute(
        """INSERT OR IGNORE INTO export_members
           (export_id, ordinal, name, size, digest, mime_type, storage_path, status)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            export_id,
            member.ordinal,
            member.name,
            member.size,
            member.digest,
            member.mime_type,
            storage_path,
            member.status,
        ),
    )


def _read_catalog(database: Path, select: str, args: tuple = ()) -> list[dict]:
    with closing(
        sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True)
    ) as conn:
        conn.row_factory = sqlite3.Row
        if not conn.execute(
            "SELECT 1 FROM sqlite_master WHERE name = 'source_exports'"
        ).fetchone():
            return []
        return [dict(row) for row in conn.execute(select, args)]


def list_source_exports(database: Path) -> list[dict]:
    """Return durable import state and receipts without opening the database for writes."""
    results = _read_catalog(
        database, "SELECT * FROM source_exports ORDER BY created_at DESC, identity"
    )
    for row in results:
        if row["receipt"]:
            row["receipt"] = json.loads(row["receipt"])
    return results


def list_export_members(database: Path, export_id: str) -> list[dict]:
    """Return raw member evidence to the local archive operator."""
    return _read_catalog(
        database,
        "SELECT * FROM export_members WHERE export_id = ? ORDER BY ordinal",
        (export_id,),
    )


def copy_export_member(
    database: Path, export_id: str, ordinal: int, destination: Path
) -> None:
    """Verify and copy preserved bytes to a newly created local file."""
    database = database.resolve()
    rows = _read_catalog(
        database,
        "SELECT * FROM export_members WHERE export_id = ? AND ordinal = ?",
        (export_id, ordinal),
    )
    if not rows or not rows[0]["storage_path"]:
        raise ValueError("Source member has no preserved bytes")
    evidence = rows[0]
    path = database.parent / evidence["storage_path"]
    root = source_store(database)
    if path.is_symlink() or path.parent.resolve() not in (
        root / "members",
        root / "quarantine",
    ):
        raise ValueError("Member storage reference is outside the source store")
    with tempfile.TemporaryDirectory(
        prefix=".source-copy-", dir=destination.parent
    ) as temp:
        staged = Path(temp) / "member"
        with _open_regular(path) as stream:
            digest, size, _ = _stage(stream, staged, evidence["size"])
        if digest != evidence["digest"] or size != evidence["size"]:
            raise ValueError("Source member failed byte verification")
        destination.hardlink_to(staged)
