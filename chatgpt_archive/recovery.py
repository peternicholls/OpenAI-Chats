"""Inventory and explicitly recover referenced raster files without modifying the database."""

import ast
import hashlib
import json
import os
import re
import sqlite3
import stat
import uuid
import zipfile
from collections import Counter, defaultdict
from contextlib import contextmanager
from pathlib import Path, PurePosixPath

from chatgpt_archive import importer
from chatgpt_archive.media import (
    asset_member_id,
    asset_pointer_id,
    get_archive_media_dir,
    imported_media_dir,
    raster_extension,
)

ID = re.compile(r"(?:file_[0-9a-f]+|file-[A-Za-z0-9]+)\Z")
CHUNK_SIZE = 1024 * 1024
STATUSES = (
    "available",
    "already_present",
    "missing",
    "ambiguous",
    "unsupported",
    "conflicting",
    "skipped",
)


def pointer(part):
    return asset_pointer_id(part)


def stored_refs(db):
    if not db.is_file():
        raise ValueError("Database does not exist")
    conn = sqlite3.connect(db.resolve().as_uri() + "?mode=ro", uri=True)
    try:
        columns = {r[1] for r in conn.execute("PRAGMA table_info(messages)")}
        payload = "m.source_payload" if "source_payload" in columns else "NULL"
        rows = conn.execute(f"""SELECT c.openai_id, m.openai_id, m.content, {payload}
            FROM messages m JOIN conversations c ON c.id=m.conversation_id
            ORDER BY c.openai_id, m.id""")
        refs = set()
        for conv, msg, content, raw in rows:
            parts = []
            try:
                data = json.loads(raw) if raw else {}
                if isinstance(data, dict) and isinstance(data.get("content"), dict):
                    parts.extend(data["content"].get("parts") or [])
            except (ValueError, TypeError):
                pass
            for line in (content or "").splitlines():
                if "asset_pointer" in line and line.strip().startswith("{"):
                    try:
                        parts.append(ast.literal_eval(line.strip()))
                    except (SyntaxError, ValueError):
                        continue
            refs.update(
                (conv, msg, asset)
                for part in parts
                if (asset := pointer(part)) is not None
            )
        return refs
    finally:
        conn.close()


def export_refs(source):
    refs = set()
    for record in importer._read_archive(source):
        conv = record.get("id") or record.get("conversation_id")
        for node_id, node in (record.get("mapping") or {}).items():
            if not isinstance(node, dict) or not isinstance(node.get("message"), dict):
                continue
            content = node["message"].get("content") or {}
            for part in content.get("parts") or []:
                asset = pointer(part)
                if asset is not None and conv:
                    refs.add((conv, node_id, asset))
    return refs


def name_id(name):
    return asset_member_id(name)


def safe_member(name):
    path = PurePosixPath(name)
    return (
        bool(path.parts)
        and not path.is_absolute()
        and ".." not in path.parts
        and "\\" not in name
    )


@contextmanager
def source_index(source):
    index = defaultdict(list)
    unsafe = []
    if source.is_dir():
        root = source.resolve()
        for base, dirs, files in os.walk(root, followlinks=False):
            for name in list(dirs):
                path = Path(base) / name
                if path.is_symlink():
                    dirs.remove(name)
                    unsafe.append(str(path.relative_to(root)))
            for name in files:
                path = Path(base) / name
                if path.is_symlink() or not path.resolve().is_relative_to(root):
                    unsafe.append(str(path.relative_to(root)))
                elif path.is_file() and (asset := name_id(name)):
                    index[asset].append(
                        (str(path.relative_to(root)), path.stat().st_size, path)
                    )

        def read(entry):
            path = entry[2]
            if path.is_symlink() or not path.resolve().is_relative_to(root):
                raise ValueError("Source escaped export")
            # Open each component without following links, including during a rename race.
            parts = path.relative_to(root).parts
            directory = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
            try:
                for part in parts[:-1]:
                    child = os.open(
                        part,
                        os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                        dir_fd=directory,
                    )
                    os.close(directory)
                    directory = child
                fd = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW, dir_fd=directory)
                with os.fdopen(fd, "rb") as stream:
                    while chunk := stream.read(CHUNK_SIZE):
                        yield chunk
            finally:
                os.close(directory)

        yield index, unsafe, read
    else:
        with zipfile.ZipFile(source) as archive:
            for item in archive.infolist():
                if not safe_member(item.filename) or stat.S_ISLNK(
                    item.external_attr >> 16
                ):
                    unsafe.append(item.filename)
                elif not item.is_dir() and (
                    asset := name_id(PurePosixPath(item.filename).name)
                ):
                    index[asset].append((item.filename, item.file_size, item))

            def read(entry):
                with archive.open(entry[2]) as stream:
                    while chunk := stream.read(CHUNK_SIZE):
                        yield chunk

            yield index, unsafe, read


def digest(data):
    return hashlib.sha256(data).hexdigest()


def inspect_chunks(chunks, output=None):
    """Hash and inspect a stream while optionally copying it."""
    checksum = hashlib.sha256()
    size = 0
    header = b""
    for chunk in chunks:
        if len(header) < 12:
            header += chunk[: 12 - len(header)]
        checksum.update(chunk)
        size += len(chunk)
        if output is not None:
            output.write(chunk)
    return size, checksum.hexdigest(), raster_extension(header)


def inspect_file(path):
    with path.open("rb") as stream:
        return inspect_chunks(iter(lambda: stream.read(CHUNK_SIZE), b""))


def inventory(db, source, media=None, archive_dir=None):
    # Canonicalize the user-selected database parent (e.g. macOS /tmp).
    store = media or imported_media_dir(db.parent.resolve() / db.name)
    if any(p.is_symlink() for p in (store.absolute(), *store.absolute().parents)):
        raise ValueError("Destination contains a symlink")
    archive = get_archive_media_dir(
        db.parent.resolve() / db.name, archive_dir
    ).absolute()
    if not archive.is_symlink():
        archive = archive.parent.resolve() / archive.name
    refs = stored_refs(db)
    exported = export_refs(source)
    rows = []
    directory_index = {}

    def existing_files(directory, asset):
        if directory not in directory_index:
            files = defaultdict(list)
            unsafe = any(p.is_symlink() for p in (directory, *directory.parents))
            if not unsafe and directory.is_dir():
                for path in directory.iterdir():
                    match = re.match(
                        r"^(file_[0-9a-f]+|file-[A-Za-z0-9]+)(?:-|\.dat$)", path.name
                    )
                    if not match:
                        match = re.search(
                            r"#(file_[0-9a-f]+|file-[A-Za-z0-9]+)#", path.name
                        )
                    if match:
                        files[match[1]].append(path)
            directory_index[directory] = files, unsafe
        files, unsafe = directory_index[directory]
        return files.get(asset, []), unsafe

    with source_index(source) as (index, unsafe, read):
        for conv, msg, asset in sorted(refs):
            row = {"conversation": conv, "message": msg, "asset": asset, "bytes": 0}

            def mark(status, reason, row=row):
                row.update(status=status, reason=reason)
                rows.append(row)

            if not ID.fullmatch(asset):
                mark("skipped", "Unsafe or unsupported asset ID")
                continue
            if (conv, msg, asset) not in exported:
                mark("missing", "Pointer absent from corresponding export message")
                continue
            matches = index.get(asset, [])
            if not matches:
                mark("missing", "No exact ID file")
                continue
            if len(matches) != 1:
                mark("ambiguous", "Multiple exact ID files")
                continue
            entry = matches[0]
            row.update(source=entry[0], bytes=entry[1])
            try:
                size, checksum, extension = inspect_chunks(read(entry))
            except (OSError, ValueError, RuntimeError, zipfile.BadZipFile) as exc:
                mark("skipped", f"Read failed: {exc}")
                continue
            if size != entry[1]:
                mark("skipped", "Size changed during read")
                continue
            if not extension:
                mark("unsupported", "Unsupported raster signature")
                continue
            row["sha256"] = checksum
            directories = [store, archive]
            if re.fullmatch(r"[A-Za-z0-9_-]+", conv):
                directories.extend(archive / conv / kind for kind in ("image", "audio"))
            existing = set()
            unsafe_destination = False
            for directory in set(directories):
                paths, unsafe_dir = existing_files(directory, asset)
                unsafe_destination |= unsafe_dir
                for path in paths:
                    if path.is_symlink():
                        unsafe_destination = True
                    elif path.is_file():
                        existing.add(path)
            if unsafe_destination:
                mark("conflicting", "Symlink in media lookup")
            elif len(existing) > 1:
                mark("conflicting", "Multiple existing media files")
            elif existing:
                path = existing.pop()
                if (
                    path.stat().st_size == size
                    and inspect_file(path)[1] == row["sha256"]
                ):
                    mark("already_present", "Identical existing media")
                else:
                    mark("conflicting", "Existing media differs")
            else:
                mark("available", "Verified raster")
    return {
        "store": str(store.absolute()),
        "archive_dir": str(archive),
        "assets": rows,
        "unsafe_entries": sorted(unsafe),
        "counts": dict(Counter(r["status"] for r in rows)),
        "bytes": {
            s: sum(r["bytes"] for r in rows if r["status"] == s) for s in STATUSES
        },
    }


def recover(db, source, media=None, limit=None, reviewed=None, archive_dir=None, assets=None):
    """Reinventory and copy at most limit unique assets. Return an auditable receipt."""
    if limit is not None and limit < 1:
        raise ValueError("Batch limit must be positive")
    report = inventory(db, source, media, archive_dir)
    if reviewed is not None and report != reviewed:
        raise ValueError("Inventory changed; create and review a fresh inventory")
    store = Path(report["store"])
    if source.is_dir() and store.is_relative_to(source.resolve()):
        raise ValueError("Media store must be outside the original export")
    if any(p.is_symlink() for p in (store, *store.parents)):
        raise ValueError("Destination contains a symlink")
    selected = {}
    for row in report["assets"]:
        if row["status"] == "available":
            selected.setdefault(row["asset"], row)
    if assets:
        unavailable = set(assets) - selected.keys()
        if unavailable:
            raise ValueError(f"Selected assets are not available: {sorted(unavailable)}")
        selected = {asset: row for asset, row in selected.items() if asset in assets}
    store.mkdir(mode=0o700, parents=True, exist_ok=True)
    receipt = store / f"recovery-{uuid.uuid4().hex}.jsonl"
    created = []
    directory = os.open(store, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        log_fd = os.open(
            receipt.name, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600, dir_fd=directory
        )
        with (
            os.fdopen(log_fd, "w", encoding="utf-8") as log,
            source_index(source) as (index, _, read),
        ):
            for asset, row in list(selected.items())[:limit]:
                matches = index.get(asset, [])
                if (
                    len(matches) != 1
                    or matches[0][0] != row["source"]
                ):
                    continue
                target = f"{asset}-imported.dat"
                temporary = f".recovery-{uuid.uuid4().hex}"
                fd = os.open(
                    temporary,
                    os.O_WRONLY | os.O_CREAT | os.O_EXCL,
                    0o600,
                    dir_fd=directory,
                )
                try:
                    with os.fdopen(fd, "wb") as temp:
                        size, checksum, extension = inspect_chunks(read(matches[0]), temp)
                        temp.flush()
                        os.fsync(temp.fileno())
                    if size != row["bytes"] or checksum != row["sha256"] or not extension:
                        continue
                    try:
                        os.link(
                            temporary,
                            target,
                            src_dir_fd=directory,
                            dst_dir_fd=directory,
                            follow_symlinks=False,
                        )
                    except FileExistsError:
                        continue
                    entry = {
                        "file": target,
                        "sha256": row["sha256"],
                        "bytes": size,
                    }
                    log.write(json.dumps(entry) + "\n")
                    log.flush()
                    os.fsync(log.fileno())
                    created.append(entry)
                finally:
                    os.unlink(temporary, dir_fd=directory)
    finally:
        os.close(directory)
    return {
        "receipt": str(receipt),
        "created": created,
        "remaining_candidates": len(selected) - len(created),
    }
