import hashlib
import stat
from contextlib import closing
from zipfile import ZipFile, ZipInfo

import pytest

from chatgpt_archive.db import get_connection
from chatgpt_archive.importer import refresh_archive


def test_member_inventory_retains_unsafe_and_conflicting_regular_bytes(tmp_path):
    source = tmp_path / "source.zip"
    database = tmp_path / "index.db"
    link = ZipInfo("linked.json")
    link.create_system = 3
    link.external_attr = (stat.S_IFLNK | 0o777) << 16
    with ZipFile(source, "w") as export:
        export.writestr(
            "conversations.json", '[{"id":"demo","future":{"key":1,"key":1}}]'
        )
        export.writestr("../outside.sql", "unknown SQL")
        export.writestr("duplicate.bin", "first")
        with pytest.warns(UserWarning, match="Duplicate name"):
            export.writestr("duplicate.bin", "second")
        export.writestr(link, "/path/to/secret")
    receipt = refresh_archive(source, database).fidelity
    assert receipt["quarantined"] == 4
    assert receipt["duplicate_keys"] == 1
    assert not (tmp_path / "outside.sql").exists()
    with closing(get_connection(database)) as conn:
        rows = conn.execute(
            "SELECT name, status, digest, storage_path FROM export_members ORDER BY ordinal"
        ).fetchall()
        assert [row["status"] for row in rows] == [
            "unsafe_path",
            "preserved",
            "duplicate_path",
            "duplicate_path",
            "symlink",
        ]
        for row, body in zip(
            [rows[0], *rows[2:4]], (b"unknown SQL", b"first", b"second"), strict=True
        ):
            assert row["digest"] == hashlib.sha256(body).hexdigest()
            assert (tmp_path / row["storage_path"]).read_bytes() == body
            assert "/quarantine/" in row["storage_path"]
        assert rows[-1]["storage_path"] is None


def test_extracted_member_symlink_is_inventoried_without_following_it(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    (source / "conversations.json").write_text('[{"id":"demo"}]')
    secret = tmp_path / "secret"
    secret.write_bytes(b"must not be copied")
    (source / "link.txt").symlink_to(secret)
    database = tmp_path / "index.db"
    refresh_archive(source, database)
    with closing(get_connection(database)) as conn:
        row = conn.execute(
            "SELECT status, digest FROM export_members WHERE name = 'link.txt'"
        ).fetchone()
        assert tuple(row) == ("symlink", None)


def test_ambiguous_record_does_not_withhold_an_unrelated_valid_record(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    (source / "conversations.json").write_text(
        '[{"id":"ambiguous","future":{"same":1,"same":2}},{"id":"valid","title":"Independent record"}]'
    )
    database = tmp_path / "index.db"
    result = refresh_archive(source, database)
    assert result.fidelity["duplicate_keys"] == 1
    assert result.fidelity["quarantined"] == 1
    with closing(get_connection(database)) as conn:
        assert (
            conn.execute("SELECT openai_id FROM conversations").fetchone()[0] == "valid"
        )
        assert conn.execute("SELECT count(*) FROM conversations").fetchone()[0] == 1
