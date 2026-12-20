import json
from contextlib import closing

from chatgpt_archive.db import get_connection
from chatgpt_archive.importer import refresh_archive


def build_export(path):
    files = {
        "conversations.json": [{"id": "chat-1", "title": "Synthetic chat"}],
        "library_files.json": [
            {
                "file_id": "file_demo",
                "file_name": "Demo file",
                "uploading_account_user_id": "PRIVATE",
            }
        ],
        "codex.json": [
            {"id": "task-1", "title": "Task", "turns": [{"input": "PRIVATE"}]}
        ],
        "shared_conversations.json": [
            {"id": "share-1", "conversation_id": "chat-1", "title": "Shared chat"}
        ],
        "message_feedback.json": [
            {
                "id": "rating-1",
                "conversation_id": "chat-1",
                "rating": "thumbs_up",
                "user_id": "PRIVATE",
            }
        ],
        "group_chats.json": {
            "chats": [{"id": "group-1", "name": "Group", "members": ["PRIVATE"]}]
        },
        "conversation_summaries.json": [{"chat-1": "Synthetic summary"}],
        "sites/project/project.json": {
            "id": "site-1",
            "corpus": "habitat_app_project",
            "metadata": {"title": "Site", "slug": "site", "secret_keys": ["PRIVATE"]},
        },
        "sites/private.json": {
            "id": "secret-site",
            "corpus": "habitat_env_set",
            "metadata": {"title": "PRIVATE"},
        },
        "user.json": {"email": "PRIVATE"},
        "unknown.sql": "SELECT 'synthetic';",
    }
    for name, value in files.items():
        member = path / name
        member.parent.mkdir(parents=True, exist_ok=True)
        member.write_text(json.dumps(value) if name.endswith(".json") else value)
    return path


def test_supported_auxiliary_records_have_safe_fields_and_member_provenance(tmp_path):
    from chatgpt_archive.auxiliary import list_records

    source = build_export(tmp_path / "source")
    database = tmp_path / "test.db"
    refresh_archive(source, database)
    refresh_archive(source, database)
    with closing(get_connection(database)) as conn:
        assert conn.execute("SELECT count(*) FROM auxiliary_records").fetchone()[0] == 7
        for corpus, key in (
            ("library", "file_demo"),
            ("codex", "task-1"),
            ("shared_conversations", "share-1"),
            ("message_feedback", "rating-1"),
            ("group_chats", "group-1"),
            ("sites", "site-1"),
            ("conversation_summaries", "chat-1"),
        ):
            page = list_records(conn, corpus)
            assert [record["source_id"] for record in page["records"]] == [key]
            assert "PRIVATE" not in json.dumps(page)
            assert page["records"][0]["provenance"][0]["member"].endswith(".json")
        assert conn.execute(
            "SELECT digest FROM export_members WHERE name = 'unknown.sql'"
        ).fetchone()[0]
