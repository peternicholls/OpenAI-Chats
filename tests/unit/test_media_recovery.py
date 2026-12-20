"""Recovery uses old rows and never writes to the database or export."""

import json
import sqlite3
import zipfile

import pytest

from chatgpt_archive import recovery

CONV = "6b256dbe-feac-83eb-9806-4298904457ac"
MSG = "21883bf3-a38a-4b4a-a6a5-936ca958187d"
ASSET = "file_0000000003048243908089b95f2f5cb3"
WEBP = b"RIFF" + (8).to_bytes(4, "little") + b"WEBPtest"


def fixture(tmp_path, scheme="sediment", zipped=False, assets=None):
    db = tmp_path / "archive.db"
    part = {
        "content_type": "image_asset_pointer",
        "asset_pointer": f"{scheme}://{ASSET}",
    }
    with sqlite3.connect(db) as conn:
        conn.executescript("""
        CREATE TABLE conversations(id INTEGER PRIMARY KEY, openai_id TEXT);
        CREATE TABLE messages(id INTEGER PRIMARY KEY, conversation_id INTEGER,
          openai_id TEXT, content TEXT);
        """)
        conn.execute("INSERT INTO conversations VALUES (1, ?)", (CONV,))
        conn.execute(
            "INSERT INTO messages VALUES (1, 1, ?, ?)",
            (MSG, "Before\n" + str(part) + "\nAfter"),
        )
    records = [
        {"id": CONV, "mapping": {MSG: {"message": {"content": {"parts": [part]}}}}}
    ]
    files = {"conversations.json": json.dumps(records).encode()}
    files.update(assets if assets is not None else {ASSET + ".dat": WEBP})
    source = tmp_path / ("export.zip" if zipped else "export")
    if zipped:
        with zipfile.ZipFile(source, "w") as archive:
            for name, data in files.items():
                archive.writestr(name, data)
    else:
        source.mkdir()
        for name, data in files.items():
            path = source / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
    return db, source


@pytest.mark.parametrize("scheme", ["sediment", "file-service"])
@pytest.mark.parametrize("zipped", [False, True])
def test_recovery_old_database(tmp_path, scheme, zipped):
    db, source = fixture(tmp_path, scheme, zipped)
    before = db.read_bytes()
    report = recovery.inventory(db, source)
    assert report["counts"] == {"available": 1}
    assert not recovery.imported_media_dir(db).exists()
    result = recovery.recover(db, source, limit=1)
    assert len(result["created"]) == 1
    assert recovery.inventory(db, source)["counts"] == {"already_present": 1}
    assert recovery.recover(db, source)["created"] == []
    assert db.read_bytes() == before


@pytest.mark.parametrize(
    ("assets", "status"),
    [
        ({}, "missing"),
        ({ASSET + ".dat": b"not an image"}, "unsupported"),
        ({ASSET + ".dat": WEBP, "other/" + ASSET + "-copy.dat": WEBP}, "ambiguous"),
    ],
)
def test_failure_inventory(tmp_path, assets, status):
    db, source = fixture(tmp_path, zipped=True, assets=assets)
    assert recovery.inventory(db, source)["counts"] == {status: 1}
    assert recovery.recover(db, source)["created"] == []


def test_large_image_recovered_without_size_limit(tmp_path):
    large = WEBP + b"x" * (17 * 1024 * 1024)
    db, source = fixture(tmp_path, zipped=True, assets={ASSET + ".dat": large})
    assert recovery.inventory(db, source)["counts"] == {"available": 1}
    assert recovery.recover(db, source)["created"][0]["bytes"] == len(large)


def test_conflict_and_unsafe_zip(tmp_path):
    db, source = fixture(
        tmp_path,
        zipped=True,
        assets={
            ASSET + ".dat": WEBP,
            "../escape.dat": WEBP,
        },
    )
    store = recovery.imported_media_dir(db)
    store.mkdir()
    target = store / (ASSET + "-imported.dat")
    target.write_bytes(b"conflict")
    report = recovery.inventory(db, source)
    assert report["counts"] == {"conflicting": 1}
    assert report["unsafe_entries"] == ["../escape.dat"]
    assert recovery.recover(db, source)["created"] == []
    assert target.read_bytes() == b"conflict"


def test_symlink_source_and_destination(tmp_path):
    db, source = fixture(tmp_path)
    (source / (ASSET + ".dat")).unlink()
    outside = tmp_path / "outside"
    outside.write_bytes(WEBP)
    (source / (ASSET + ".dat")).symlink_to(outside)
    assert recovery.inventory(db, source)["unsafe_entries"]
    store = recovery.imported_media_dir(db)
    store.symlink_to(tmp_path, target_is_directory=True)
    with pytest.raises(ValueError, match="symlink"):
        recovery.recover(db, source)


def test_tuple_mismatch_and_batch_resume(tmp_path):
    db, source = fixture(tmp_path)
    second = "file_abcdef123456"
    part = {
        "content_type": "image_asset_pointer",
        "asset_pointer": "file-service://" + second,
    }
    with sqlite3.connect(db) as conn:
        conn.execute("INSERT INTO messages VALUES (2, 1, ?, ?)", ("second", str(part)))
    (source / (second + ".dat")).write_bytes(WEBP)
    records = json.loads((source / "conversations.json").read_text())
    records[0]["mapping"]["wrong"] = {"message": {"content": {"parts": [part]}}}
    (source / "conversations.json").write_text(json.dumps(records))
    assert recovery.inventory(db, source)["counts"] == {"available": 1, "missing": 1}
    records[0]["mapping"]["second"] = records[0]["mapping"].pop("wrong")
    (source / "conversations.json").write_text(json.dumps(records))
    assert len(recovery.recover(db, source, limit=1)["created"]) == 1
    assert len(recovery.recover(db, source, limit=1)["created"]) == 1
    assert recovery.recover(db, source, limit=1)["created"] == []


def test_exact_dat_api_root_and_conversation(tmp_path, monkeypatch):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    from api.routers.media import router
    from api.services import media_service

    db, source = fixture(tmp_path)
    archive = tmp_path / "media"
    monkeypatch.setenv("CHATGPT_ARCHIVE_DB", str(db))
    monkeypatch.setenv("CHATGPT_ARCHIVE_DIR", str(archive))
    recovery.recover(db, source)
    scoped = archive / CONV / "image"
    scoped.mkdir(parents=True)
    (scoped / (ASSET + ".dat")).write_bytes(WEBP)
    app = FastAPI()
    app.include_router(router)
    client = TestClient(app)
    for url in (f"/api/media/root/{ASSET}", f"/api/media/{CONV}/{ASSET}"):
        response = client.get(url)
        assert response.status_code == 200
        assert response.headers["content-type"] == "image/webp"
        assert response.content == WEBP
    content, attachments = media_service.resolve_message_content(
        "Before\n"
        + str({"asset_pointer": "sediment://" + ASSET})
        + "\nAfter\n"
        + str({"asset_pointer": "file-service://file_ffff"}),
        CONV,
    )
    assert content == "Before\n[[ATTACHMENT:0]]\nAfter\n[[ATTACHMENT:1]]"
    assert [a.found for a in attachments] == [True, False]


def test_reviewed_inventory_required_and_checked(tmp_path):
    from click.testing import CliRunner

    from chatgpt_archive.cli import main

    db, source = fixture(tmp_path)
    runner = CliRunner()
    args = ["--db", str(db), "recover-media", str(source)]
    assert runner.invoke(main, args + ["--apply"]).exit_code != 0
    dry = runner.invoke(main, args)
    assert dry.exit_code == 0
    plan = tmp_path / "review.json"
    plan.write_text(dry.output)
    (source / (ASSET + ".dat")).write_bytes(WEBP + b"changed")
    result = runner.invoke(main, args + ["--apply", "--inventory", str(plan)])
    assert result.exit_code != 0
    assert "Inventory changed" in result.output
    assert not recovery.imported_media_dir(db).exists()
    (source / (ASSET + ".dat")).write_bytes(WEBP)
    result = runner.invoke(main, args + ["--apply", "--inventory", str(plan), "--limit", "1"])
    assert result.exit_code == 0, result.output
    assert len(json.loads(result.output)["created"]) == 1


def test_select_asset(tmp_path):
    db, source = fixture(tmp_path)
    plan = recovery.inventory(db, source)
    with pytest.raises(ValueError, match="not available"):
        recovery.recover(db, source, reviewed=plan, assets=["file_dead"])
    assert not recovery.imported_media_dir(db).exists()
    result = recovery.recover(db, source, reviewed=plan, assets=[ASSET], limit=1)
    assert len(result["created"]) == 1


def test_preserved_asset_evidence_uses_original_name_signature_and_revision(tmp_path):
    import json
    from contextlib import closing

    from chatgpt_archive.db import get_connection
    from chatgpt_archive.importer import refresh_archive
    from chatgpt_archive.media import get_source_assets

    source = tmp_path / "export"
    source.mkdir()
    pointer = {"content_type": "image_asset_pointer", "asset_pointer": "sediment://file_demo"}
    missing = {"content_type": "file_asset_pointer", "asset_pointer": "file-service://file_missing"}
    message = {"author": {"role": "user"}, "content": {"parts": [pointer, pointer, missing]}}
    (source / "conversations.json").write_text(json.dumps([
        {"id": "assets", "current_node": "n", "mapping": {"n": {"message": message}}}
    ]))
    (source / "conversation_asset_file_names.json").write_text(json.dumps({"file_demo.dat": "Original.png"}))
    (source / "file_demo.dat").write_bytes(b"RIFF0000WEBPVP8 ")
    database = tmp_path / "test.db"
    refresh_archive(source, database)
    with closing(get_connection(database)) as conn:
        revision = conn.execute("SELECT source_revision FROM conversations").fetchone()[0]
        assets = get_source_assets(conn, "assets", revision, "n")
        assert assets["file_demo"].state == "available"
        assert assets["file_demo"].original_name == "Original.png"
        assert assets["file_demo"].mime_type == "image/webp"
        assert assets["file_demo"].digest
        assert assets["file_missing"].state == "missing"
        assert conn.execute("SELECT count(*) FROM source_asset_refs WHERE asset_id = 'file_demo'").fetchone()[0] == 2
    (source / "file_demo.dat").write_bytes(b"a different body")
    refresh_archive(source, database)
    with closing(get_connection(database)) as conn:
        assert get_source_assets(conn, "assets", revision, "n")["file_demo"].state == "conflicting"
