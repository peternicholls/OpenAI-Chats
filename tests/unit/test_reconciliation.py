"""Disposable database coverage for source evidence repair."""

import json
import sqlite3
from contextlib import closing

import pytest

from chatgpt_archive.importer import InvalidJSONError, refresh_archive
from chatgpt_archive.reconciliation import (
    backfill_missing_source_fields as apply_backfill, create_reviewed_plan, reconcile,
)


def backfill_missing_source_fields(database, source, backup, *, conversation_id=None, node_id=None):
    plan = create_reviewed_plan(database, source, conversation_id=conversation_id, node_id=node_id)
    return apply_backfill(database, source, backup, reviewed_plan=plan)


def test_source_round_trip_and_repair(tmp_path):
    source = tmp_path / "conversations.json"
    db = tmp_path / "archive.db"
    pointer = {"content_type": "image_asset_pointer", "asset_pointer": "sediment://file-example"}
    metadata = {"content_references": [{"type": "file", "id": "synthetic"}]}

    def node(parts, parent=None):
        return {
            "parent": parent,
            "message": {
                "author": {"role": "assistant"},
                "content": {"content_type": "multimodal_text", "parts": parts},
                "metadata": metadata,
            },
        }

    chat = {
        "id": "chat",
        "current_node": "one",
        "update_time": 1,
        "mapping": {
            "root": {"message": None},
            "one": node(["before", pointer, None, "after"], "root"),
            "conflict": node(["canonical"], "one"),
            "stored-only": node(["stored only"], "one"),
            "db-duplicate": node(["duplicate database row"], "one"),
        },
    }
    source.write_text(json.dumps([chat]))
    refresh_archive(tmp_path, db)
    with closing(sqlite3.connect(db)) as conn, conn:
        row = conn.execute(
            "SELECT content, parent_id, metadata, source_payload FROM messages WHERE openai_id = 'one'"
        ).fetchone()
        assert row == (
            f"before\n{pointer}\nafter",
            "root",
            json.dumps(metadata),
            json.dumps(
                {
                    "version": 1,
                    "source_order": 1,
                    "content": chat["mapping"]["one"]["message"]["content"],
                }
            ),
        )
        conn.execute(
            "UPDATE messages SET parent_id=NULL, metadata='{}', source_payload=NULL WHERE openai_id='one'"
        )
        conn.execute(
            "UPDATE messages SET content='different', metadata='{}' WHERE openai_id='conflict'"
        )
        conn.execute("UPDATE conversations SET source_current_node=NULL")
        conn.execute(
            """INSERT INTO messages (conversation_id, openai_id, author_role)
               SELECT conversation_id, openai_id, author_role FROM messages WHERE openai_id='db-duplicate'"""
        )

    del chat["mapping"]["stored-only"]
    chat["mapping"]["added"] = node(["new turn"], "one")
    source.write_text(json.dumps([chat]))
    report = reconcile(db, tmp_path)
    by_key = {(item.node_id, item.field): item.status for item in report}
    assert by_key["one", "metadata"] == "missing"
    assert by_key["conflict", "content"] == "conflicting"
    assert by_key["added", "message"] == "absent_database"
    assert by_key["stored-only", "message"] == "absent_source"
    assert by_key["db-duplicate", "message"] == "duplicate_database"
    assert reconcile(db, tmp_path) == report

    backup = tmp_path / "backup.db"
    repaired = backfill_missing_source_fields(db, tmp_path, backup)
    assert reconcile(backup, tmp_path) == report
    assert {item.field for item in repaired if item.status == "filled"} == {
        "parent_id",
        "metadata",
        "source_payload",
        "source_current_node",
    }
    assert not any(
        item.status == "filled"
        for item in backfill_missing_source_fields(db, tmp_path, tmp_path / "repeat.db")
    )
    assert refresh_archive(tmp_path, db).delta.messages_added == 1
    assert refresh_archive(tmp_path, db).delta.no_changes
    assert any(
        item.node_id == "added" and item.field == "metadata" and item.status == "equal"
        for item in reconcile(db, tmp_path)
    )

    repeated = json.dumps([chat, chat])
    source.write_text(repeated)
    assert reconcile(db, tmp_path)[0].status == "duplicate_source"
    source.write_text(json.dumps([chat]).replace('"added":', '"added": null, "added":'))
    assert any(
        item.node_id == "added" and item.status == "duplicate_source"
        for item in reconcile(db, tmp_path)
    )

    source.write_text(json.dumps([chat]))
    with closing(sqlite3.connect(db)) as conn, conn:
        conn.execute("UPDATE messages SET parent_id=NULL, metadata='{}' WHERE openai_id='one'")
        conn.execute("""CREATE TRIGGER abort_repair BEFORE UPDATE OF metadata ON messages
               BEGIN SELECT RAISE(ABORT, 'repair aborted'); END""")
    with pytest.raises(sqlite3.IntegrityError, match="repair aborted"):
        backfill_missing_source_fields(db, tmp_path, tmp_path / "write-rollback.db")
    with closing(sqlite3.connect(db)) as conn:
        assert conn.execute(
            "SELECT parent_id, metadata FROM messages WHERE openai_id='one'"
        ).fetchone() == (None, "{}")

    with closing(sqlite3.connect(db)) as conn, conn:
        conn.execute("ALTER TABLE messages DROP COLUMN source_payload")
    source.write_text("broken JSON")
    with pytest.raises(InvalidJSONError):
        backfill_missing_source_fields(db, tmp_path, tmp_path / "rollback.db")
    with closing(sqlite3.connect(db)) as conn:
        assert "source_payload" not in {
            row[1] for row in conn.execute("PRAGMA table_info(messages)")
        }


def test_scoped_link_metadata_repair_leaves_other_rows_and_conflicts_for_review(tmp_path):
    source = tmp_path / "conversations.json"
    db = tmp_path / "archive.db"
    metadata = {
        "search_result_groups": [{"entries": [{"title": "Report", "url": "https://example.com"}]}]
    }
    source.write_text(
        json.dumps(
            [
                {
                    "id": "chat",
                    "mapping": {
                        key: {
                            "message": {
                                "author": {"role": "assistant"},
                                "content": {"parts": [key]},
                                "metadata": metadata,
                            }
                        }
                        for key in ("target", "other")
                    },
                }
            ]
        )
    )
    refresh_archive(tmp_path, db)
    with closing(sqlite3.connect(db)) as conn, conn:
        conn.execute("UPDATE messages SET metadata='{}', source_payload=NULL")
    scope = {"conversation_id": "chat", "node_id": "target"}
    report = reconcile(db, tmp_path, **scope)
    assert {item.source_member for item in report} == {source.name}
    assert {item.node_id for item in report} == {"target"}
    backup = tmp_path / "backup.db"
    result = backfill_missing_source_fields(db, tmp_path, backup, **scope)
    assert [item.field for item in result if item.status == "filled"] == ["metadata"]
    assert reconcile(backup, tmp_path, **scope) == report
    with closing(sqlite3.connect(db)) as conn:
        assert conn.execute(
            "SELECT openai_id, metadata, source_payload FROM messages ORDER BY openai_id"
        ).fetchall() == [("other", "{}", None), ("target", json.dumps(metadata), None)]

    source.write_text(source.read_text().replace('"parts":', '"parts": ["wrong"], "parts":'))
    result = reconcile(db, tmp_path, **scope)
    assert [(item.field, item.status) for item in result] == [("message", "duplicate_source")]


def test_reviewed_plan_uses_backup_and_resumes_after_atomic_rollback(tmp_path):
    from pathlib import Path

    from chatgpt_archive.db import init_db
    from chatgpt_archive.reconciliation import apply_reviewed_plan, create_reviewed_plan

    fixtures = Path(__file__).parents[1] / "fixtures" / "export_fidelity"
    source = fixtures / "split"
    database = tmp_path / "legacy.db"
    backup = tmp_path / "backup.db"
    with closing(init_db(database)) as conn, conn:
        conn.executescript((fixtures / "history/legacy.sql").read_text())
        conn.execute(
            """CREATE TRIGGER abort_review BEFORE UPDATE OF source_payload ON messages
               BEGIN SELECT RAISE(ABORT, 'review interrupted'); END"""
        )
    before = database.read_bytes()
    plan = create_reviewed_plan(database, source)
    assert database.read_bytes() == before
    assert any(f["status"] == "structural_source" for f in plan["findings"])
    assert any(f["field"] == "source_revision" for f in plan["findings"])
    assert any(f["field"] == "member" for f in plan["findings"])

    with pytest.raises(sqlite3.IntegrityError, match="review interrupted"):
        apply_reviewed_plan(database, source, backup, plan)
    assert backup.exists()
    assert create_reviewed_plan(database, source) == plan
    assert create_reviewed_plan(backup, source)["database_state"] == plan["database_state"]

    with closing(init_db(database)) as conn, conn:
        conn.execute("DROP TRIGGER abort_review")
    with pytest.raises(ValueError, match="stale"):
        apply_reviewed_plan(database, source, backup, plan)
    revised = create_reviewed_plan(database, source)
    receipt = apply_reviewed_plan(database, source, tmp_path / "second.db", revised)
    assert any(f["field"] == "source_payload" for f in receipt["applied"])
    assert apply_reviewed_plan(database, source, tmp_path / "second.db", revised) == receipt
    with closing(init_db(database)) as conn:
        assert conn.execute("SELECT is_favorite, title FROM conversations").fetchone()[:] == (1, "Local title")
        assert conn.execute("SELECT COUNT(*) FROM conversation_tags").fetchone()[0] == 1
        assert conn.execute("SELECT COUNT(*) FROM messages WHERE openai_id = 'historical'").fetchone()[0] == 1


def test_reconciliation_cli_requires_reviewed_plan(tmp_path):
    from click.testing import CliRunner
    from chatgpt_archive.cli import main
    from chatgpt_archive.db import init_db

    source = tmp_path / "source"
    source.mkdir()
    (source / "conversations.json").write_text('[{"id":"one"}]')
    database = tmp_path / "existing.db"
    init_db(database).close()
    runner = CliRunner()
    prefix = ["--db", str(database), "reconcile"]
    result = runner.invoke(main, [*prefix, "inventory", str(source)])
    assert result.exit_code == 0, result.output
    plan = tmp_path / "plan.json"
    plan.write_text(result.output)
    result = runner.invoke(
        main, [*prefix, "apply", str(source), "--plan", str(plan), "--backup", str(tmp_path / "backup.db")]
    )
    assert result.exit_code == 0, result.output
    assert json.loads(result.output)["plan_id"] == json.loads(plan.read_text())["plan_id"]


def test_reviewed_reconciliation_restarts_with_verified_backup_and_preserves_scope(tmp_path, monkeypatch):
    from pathlib import Path

    from chatgpt_archive import reconciliation
    from chatgpt_archive.db import init_db

    fixtures = Path(__file__).parents[1] / "fixtures" / "export_fidelity"
    source = fixtures / "split"
    database = tmp_path / "test.db"
    backup = tmp_path / "before.db"
    with closing(init_db(database)) as conn, conn:
        conn.executescript((fixtures / "history/legacy.sql").read_text())
    plan = reconciliation.create_reviewed_plan(database, source, conversation_id="branch-demo")
    compare = reconciliation._reconcile

    def interrupt(*args, **kwargs):
        result = compare(*args, **kwargs)
        if kwargs.get("apply"):
            raise KeyboardInterrupt
        return result

    with monkeypatch.context() as patch:
        patch.setattr(reconciliation, "_reconcile", interrupt)
        with pytest.raises(KeyboardInterrupt):
            reconciliation.apply_reviewed_plan(database, source, backup, plan)
    with closing(sqlite3.connect(backup)) as saved, closing(sqlite3.connect(tmp_path / "restored.db")) as restored:
        saved.backup(restored)
        assert restored.execute(
            "SELECT source_payload FROM messages WHERE openai_id = 'answer'"
        ).fetchone()[0] is None
        assert restored.execute("SELECT count(*) FROM conversation_tags").fetchone()[0] == 1
    receipt = reconciliation.apply_reviewed_plan(database, source, backup, plan)
    assert receipt["applied"]
    assert {change["conversation_id"] for change in receipt["applied"]} == {"branch-demo"}
    assert reconciliation.apply_reviewed_plan(database, source, backup, plan) == receipt


def test_reviewed_plan_can_adopt_the_preserved_graph_for_a_legacy_conversation(tmp_path):
    from pathlib import Path

    from chatgpt_archive.db import init_db
    from chatgpt_archive.reconciliation import apply_reviewed_plan

    fixtures = Path(__file__).parents[1] / "fixtures" / "export_fidelity"
    source = fixtures / "split"
    database = tmp_path / "legacy.db"
    with closing(init_db(database)) as conn, conn:
        conn.executescript((fixtures / "history/legacy.sql").read_text())
    refresh_archive(source, database)
    with closing(init_db(database)) as conn:
        assert conn.execute(
            "SELECT source_revision FROM conversations WHERE openai_id = 'branch-demo'"
        ).fetchone()[0] is None
    plan = create_reviewed_plan(database, source, conversation_id="branch-demo")
    assert any(change["field"] == "source_revision" for change in plan["proposed"])
    apply_reviewed_plan(database, source, tmp_path / "backup.db", plan)
    with closing(init_db(database)) as conn:
        linked = conn.execute(
            "SELECT source_revision, source_current_node, is_favorite FROM conversations WHERE openai_id = 'branch-demo'"
        ).fetchone()
        assert linked["source_current_node"] == "answer" and linked["is_favorite"] == 1
        assert conn.execute(
            "SELECT COUNT(*) FROM source_revisions WHERE digest = ?", (linked["source_revision"],)
        ).fetchone()[0] == 1
