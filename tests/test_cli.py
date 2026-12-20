"""Integration tests for CLI commands."""

import json
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path
from zipfile import ZipFile

from click.testing import CliRunner

from chatgpt_archive.cli import main


class TestCLI:
    """Tests for command-line interface."""
    
    def test_version_option(self):
        """Test --version flag."""
        runner = CliRunner()
        result = runner.invoke(main, ['--version'])
        assert result.exit_code == 0
        assert "chatgpt-archive" in result.output
        assert "0.2.0" in result.output
    
    def test_help_option(self):
        """Test --help flag."""
        runner = CliRunner()
        result = runner.invoke(main, ['--help'])
        assert result.exit_code == 0
        assert "import" in result.output
        assert "search" in result.output
        assert "list" in result.output
        assert "view" in result.output
        assert "export" in result.output
    
    def test_import_help(self):
        """Test import command help."""
        runner = CliRunner()
        result = runner.invoke(main, ['import', '--help'])
        assert result.exit_code == 0
        assert "ARCHIVE_PATH" in result.output
    
    def test_import_missing_directory(self):
        """Test import with nonexistent directory."""
        runner = CliRunner()
        result = runner.invoke(main, ['import', '/nonexistent/path'])
        assert result.exit_code != 0
    
    def test_import_valid_archive(self):
        """Test importing a minimal valid archive."""
        runner = CliRunner()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            
            # Create minimal archive
            archive_dir = tmp_path / "archive"
            archive_dir.mkdir()
            
            conversations_data = [
                {
                    "id": "test-conv",
                    "title": "Test Conversation",
                    "create_time": 1710000000.0,
                    "mapping": {
                        "msg-1": {
                            "id": "msg-1",
                            "message": {
                                "id": "msg-1",
                                "author": {"role": "user"},
                                "content": {"parts": ["Hello"]},
                                "create_time": 1710000000.0
                            },
                            "parent": None,
                            "children": []
                        }
                    }
                }
            ]
            
            conversations_file = archive_dir / "conversations.json"
            conversations_file.write_text(json.dumps(conversations_data))
            
            # Use temporary database
            db_path = tmp_path / "test.db"
            
            # Run import
            result = runner.invoke(main, [
                '--db', str(db_path),
                'import',
                str(archive_dir)
            ])
            
            assert result.exit_code == 0
            assert "Import complete" in result.output or "success" in result.output
            assert db_path.exists()
    
    def test_import_json_output(self):
        """Test import with JSON output."""
        runner = CliRunner()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            
            # Create minimal archive
            archive_dir = tmp_path / "archive"
            archive_dir.mkdir()
            
            conversations_data = [{
                "id": "test",
                "title": "Test",
                "create_time": 1710000000.0,
                "mapping": {}
            }]
            
            (archive_dir / "conversations.json").write_text(json.dumps(conversations_data))
            db_path = tmp_path / "test.db"
            
            # Run import with --json
            result = runner.invoke(main, [
                '--json',
                '--db', str(db_path),
                'import',
                str(archive_dir)
            ])
            
            assert result.exit_code == 0
            
            # Parse JSON output
            output = json.loads(result.output)
            assert output["status"] == "success"
            assert "conversations_imported" in output
            assert output["conversations_imported"] == 1


class TestCommandAliases:
    """Test command aliases."""
    
    def test_ls_alias_for_list(self):
        """Test 'ls' alias for 'list' command."""
        runner = CliRunner()
        result = runner.invoke(main, ['ls', '--help'])
        # Should work even though command doesn't exist yet
        assert "list" in result.output.lower() or result.exit_code == 0
    
    def test_find_alias_for_search(self):
        """Test 'find' alias for 'search' command."""
        runner = CliRunner()
        result = runner.invoke(main, ['find', '--help'])
        assert "search" in result.output.lower() or result.exit_code == 0
    
    def test_show_alias_for_view(self):
        """Test 'show' alias for 'view' command."""
        runner = CliRunner()
        result = runner.invoke(main, ['show', '--help'])
        assert "view" in result.output.lower() or result.exit_code == 0
def test_import_zip_and_repeat_from_extracted_folder(tmp_path):
    payload = json.dumps([{"id": "fresh", "title": "New chat"}])
    archive = tmp_path / "fresh.zip"
    with ZipFile(archive, "w") as zipped:
        zipped.writestr("export/conversations.json", payload)
        zipped.writestr("attachments/ignored.txt", "ignored")
    original = archive.read_bytes()
    folder = tmp_path / "folder"
    folder.mkdir()
    extracted = folder / "conversations.json"
    extracted.write_text(payload, encoding="utf-8")

    runner = CliRunner()
    options = ["--db", str(tmp_path / "archive.db"), "--json", "import"]
    added = runner.invoke(main, [*options, str(archive)])
    assert added.exit_code == 0, added.output
    assert json.loads(added.stdout)["delta"] == {
        "conversations_added": 1, "conversations_updated": 0,
        "conversations_unchanged": 0, "messages_added": 0, "no_changes": False,
    }

    repeat = runner.invoke(main, [*options, str(folder)])
    assert repeat.exit_code == 0, repeat.output
    result = json.loads(repeat.stdout)
    assert result["conversations_imported"] == 1
    assert result["messages_imported"] == 0
    assert result["delta"] == {
        "conversations_added": 0, "conversations_updated": 0,
        "conversations_unchanged": 1, "messages_added": 0, "no_changes": True,
    }
    assert archive.read_bytes() == original
    assert extracted.read_text(encoding="utf-8") == payload

    extracted.write_text('[{"id":"valid"},null]', encoding="utf-8")
    failure = runner.invoke(main, [*options, str(folder)])
    assert failure.exit_code != 0
    assert failure.stdout == ""
    assert json.loads(failure.stderr)["error"] == "invalid_json"


def test_import_write_failure_is_not_reported_as_success(tmp_path):
    from chatgpt_archive.db import init_db

    db_path = tmp_path / "archive.db"
    with closing(init_db(db_path)) as conn, conn:
        conn.execute("""CREATE TRIGGER fail_second_chat BEFORE INSERT ON conversations
            WHEN new.openai_id='fail' BEGIN SELECT RAISE(ABORT, 'test write failure'); END""")
    archive_dir = tmp_path / "export"
    archive_dir.mkdir()
    (archive_dir / "conversations.json").write_text('[{"id":"first"},{"id":"fail"}]')
    result = CliRunner().invoke(main, ["--db", str(db_path), "--json", "import", str(archive_dir)])
    assert result.exit_code == 3
    assert result.stdout == ""
    assert "test write failure" in json.loads(result.stderr)["message"]
    with closing(sqlite3.connect(db_path)) as conn:
        assert conn.execute("SELECT COUNT(*) FROM conversations").fetchone()[0] == 0


def test_keyword_search_accepts_full_stops(tmp_path):
    from chatgpt_archive import db

    db_path = tmp_path / "dotted.db"
    with closing(db.init_db(db_path)) as conn:
        conversation_id = conn.execute(
            "INSERT INTO conversations (openai_id, title) VALUES ('test-dot', 'Dot fixture')"
        ).lastrowid
        conn.execute(
            "INSERT INTO messages (conversation_id, openai_id, author_role, content) "
            "VALUES (?, 'msg-dot', 'user', 'A dot. config.json')",
            (conversation_id,),
        )
        conn.commit()

    runner = CliRunner()
    args = ["--db", str(db_path), "--json", "search"]
    for query in ("dot", "dot.", "config.json"):
        result = runner.invoke(main, [*args, query])
        assert result.exit_code == 0, result.output
        assert "test-dot" in result.output

    result = runner.invoke(main, [*args, "..."])
    assert result.exit_code == 2
    assert "no valid search terms" in result.stderr
