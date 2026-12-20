from contextlib import closing

import pytest

from chatgpt_archive import importer
from chatgpt_archive.db import get_connection


def test_import_resume_verifies_source_and_recovers_missing_committed_blob(tmp_path):
    source = tmp_path / "export"
    source.mkdir()
    (source / "conversations.json").write_text('[{"id":"resume-demo"}]')
    attachment = source / "note.txt"
    attachment.write_bytes(b"first version")
    database = tmp_path / "index.db"

    def interrupt(*args):
        raise KeyboardInterrupt

    with pytest.raises(KeyboardInterrupt):
        importer.refresh_archive(source, database, interrupt)
    with closing(get_connection(database)) as conn:
        run = conn.execute("SELECT identity, status FROM source_exports").fetchone()
        assert run["status"] == "interrupted"
        row = conn.execute(
            "SELECT storage_path FROM export_members WHERE name = 'note.txt'"
        ).fetchone()
        (tmp_path / row["storage_path"]).unlink()
        assert conn.execute("SELECT count(*) FROM conversations").fetchone()[0] == 0
    attachment.write_bytes(b"changed source")
    with pytest.raises(importer.InvalidArchiveError, match="source identity"):
        importer.refresh_archive(source, database, resume=run["identity"])
    attachment.write_bytes(b"first version")
    result = importer.refresh_archive(source, database, resume=run["identity"])
    assert result.delta.conversations_added == 1
    assert (tmp_path / row["storage_path"]).read_bytes() == b"first version"
    assert importer.refresh_archive(source, database).delta.no_changes
    with closing(get_connection(database)) as conn:
        assert (
            conn.execute("SELECT status FROM source_exports").fetchone()[0]
            == "complete"
        )
        assert conn.execute("SELECT count(*) FROM export_members").fetchone()[0] == 2


def test_cli_inventory_and_local_member_copy_are_exact(tmp_path):
    import json
    from click.testing import CliRunner

    from chatgpt_archive.cli import main

    source = tmp_path / "source"
    source.mkdir()
    (source / "conversations.json").write_text('[{"id":"local"}]')
    (source / "unknown.bundle").write_bytes(b"original archive bytes")
    database = tmp_path / "test.db"
    result = importer.refresh_archive(source, database)
    export_id = result.fidelity["source_identity"]
    runner = CliRunner()
    prefix = ["--db", str(database), "source"]
    exports = runner.invoke(main, [*prefix, "list"])
    assert exports.exit_code == 0, exports.output
    assert json.loads(exports.output)[0]["status"] == "complete"
    members = runner.invoke(main, [*prefix, "members", export_id])
    assert members.exit_code == 0, members.output
    ordinal = next(
        row["ordinal"]
        for row in json.loads(members.output)
        if row["name"] == "unknown.bundle"
    )
    output = tmp_path / "verified.bundle"
    arguments = [*prefix, "copy-member", export_id, str(ordinal), str(output)]
    copied = runner.invoke(main, arguments)
    assert copied.exit_code == 0, copied.output
    assert output.read_bytes() == b"original archive bytes"
    assert runner.invoke(main, arguments).exit_code != 0
