import json
import shutil
from contextlib import closing
from pathlib import Path

from chatgpt_archive.db import get_connection
from chatgpt_archive.importer import refresh_archive

FIXTURES = Path(__file__).parents[1] / "fixtures" / "export_fidelity"


def test_complete_record_and_structural_nodes_survive_repeat_import(tmp_path):
    source = FIXTURES / "split"
    database = tmp_path / "test.db"
    first = refresh_archive(source, database)
    second = refresh_archive(source, database)
    assert second.delta.no_changes
    assert first.fidelity["revisions_added"] == 2
    assert second.fidelity["revisions_added"] == 0
    with closing(get_connection(database)) as conn:
        row = conn.execute(
            "SELECT record_json, canonical_version FROM source_revisions WHERE conversation_id = ?",
            ("branch-demo",),
        ).fetchone()
        assert (
            json.loads(row["record_json"])
            == json.loads((source / "conversations-000.json").read_text())[0]
        )
        assert row["canonical_version"] == 1
        assert (
            conn.execute("SELECT count(*) FROM source_revision_membership").fetchone()[
                0
            ]
            == 2
        )


def test_newer_revision_updates_projection_without_touching_existing_messages(tmp_path):
    database = tmp_path / "test.db"
    refresh_archive(FIXTURES / "split", database)
    source = tmp_path / "changed"
    source.mkdir()
    shutil.copyfile(FIXTURES / "history/revision.json", source / "conversations.json")
    newer = refresh_archive(source, database)
    assert newer.fidelity["conflicting_revisions"] == 1
    with closing(get_connection(database)) as conn:
        revisions = conn.execute(
            "SELECT digest, record_json FROM source_revisions WHERE conversation_id = 'branch-demo'"
        ).fetchall()
        assert len(revisions) == 2
        row = conn.execute(
            "SELECT title, source_current_node, source_revision FROM conversations WHERE openai_id = 'branch-demo'"
        ).fetchone()
        assert tuple(row) == (
            "Newer revision",
            "followup",
            next(
                rev["digest"]
                for rev in revisions
                if json.loads(rev["record_json"])["update_time"] == 102
            ),
        )
        assert (
            conn.execute("SELECT content FROM messages WHERE openai_id = 'question'")
            .fetchone()[0]
            .startswith("Please inspect these items.")
        )


def test_conflicting_records_in_one_export_are_preserved_without_choosing_a_projection(
    tmp_path,
):
    source = tmp_path / "source"
    shutil.copytree(FIXTURES / "split", source)
    shutil.copyfile(
        FIXTURES / "history/revision.json", source / "conversations-002.json"
    )
    database = tmp_path / "test.db"
    result = refresh_archive(source, database)
    assert result.fidelity["ambiguous_conversations"] == 1
    with closing(get_connection(database)) as conn:
        assert (
            conn.execute(
                "SELECT count(*) FROM source_revisions WHERE conversation_id = 'branch-demo'"
            ).fetchone()[0]
            == 2
        )
        assert (
            conn.execute("SELECT openai_id FROM conversations").fetchone()[0]
            == "second"
        )
