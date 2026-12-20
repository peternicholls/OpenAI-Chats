"""Tests for importer functionality."""

import json
import sqlite3
from contextlib import closing
from zipfile import ZipFile

import pytest

from chatgpt_archive import importer
from chatgpt_archive.db import init_db


def _chat(chat_id, title, time, **messages):
    return {
        "id": chat_id,
        "title": title,
        "update_time": time,
        "mapping": {
            key: {"message": {"author": {"role": "user"}, "content": {"parts": [text]}}}
            for key, text in messages.items()
        },
    }


def _export(path, *chats):
    path.mkdir(exist_ok=True)
    (path / "conversations.json").write_text(json.dumps(chats), encoding="utf-8")
    return path


def _split_export(tmp_path, zipped, payloads):
    source = tmp_path / ("source.zip" if zipped else "source")
    if zipped:
        with ZipFile(source, "w") as archive:
            for name, content in payloads.items():
                archive.writestr(name, content)
    else:
        source.mkdir()
        for name, content in payloads.items():
            path = source / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
    return source


@pytest.mark.parametrize("zipped", [False, True])
@pytest.mark.parametrize("prefix", ["", "export/"])
def test_split_export_import_and_repeat(tmp_path, zipped, prefix):
    first = _chat("first", "First", 1, one="orchid")
    second = _chat("second", "Second", 2, two="violet")
    source = _split_export(tmp_path, zipped, {
        prefix + "conversations-001.json": json.dumps([second, first]),
        prefix + "conversations-000.json": json.dumps([first]),
        prefix + "conversation_summaries.json": "{}",
    })
    db_path = tmp_path / "index.db"
    result = importer.refresh_archive(source, db_path)
    assert result.conversations_processed == 3
    assert result.delta.conversations_added == 2
    assert result.delta.messages_added == 2
    assert importer.refresh_archive(source, db_path).delta.no_changes


@pytest.mark.parametrize("zipped", [False, True])
@pytest.mark.parametrize("last_name, last_content, error", [
    ("conversations-001.json", "invalid JSON", importer.InvalidJSONError),
    ("conversations-002.json", "[]", importer.InvalidArchiveError),
    ("conversations.json", "[]", importer.InvalidArchiveError),
    ("other/conversations-001.json", "[]", importer.InvalidArchiveError),
])
def test_invalid_split_export_does_not_write(tmp_path, zipped, last_name, last_content, error):
    db_path = tmp_path / "index.db"
    source = _split_export(tmp_path, zipped, {
        "conversations-000.json": json.dumps([_chat("first", "First", 1)]),
        last_name: last_content,
    })
    with pytest.raises(error):
        importer.refresh_archive(source, db_path)
    assert not db_path.exists()


def test_empty_export_placeholder_is_reported_and_skipped(tmp_path, caplog):
    source = _export(tmp_path / "source", _chat("first", "First", 1), {})
    result = importer.refresh_archive(source, tmp_path / "index.db")
    assert result.conversations_processed == 2
    assert result.delta.conversations_added == 1
    assert "Skipping empty conversation placeholder at record 2" in caplog.text


def test_refresh_adds_only_delta_and_preserves_local_history(tmp_path):
    db_path = tmp_path / "index.db"
    saved = _chat("saved", "Before", None, original="originalorchid")
    omitted = _chat("omitted", "Omitted", 1, missing="retainedorchid")
    quiet = _chat("quiet", "Quiet", 1)
    saved["is_archived"] = True
    importer.import_archive(_export(tmp_path / "baseline", saved, omitted, quiet), db_path)
    with closing(init_db(db_path)) as conn, conn:
        saved_id = conn.execute("SELECT id FROM conversations WHERE openai_id='saved'").fetchone()[0]
        conn.execute("UPDATE conversations SET is_favorite=1 WHERE id=?", (saved_id,))
        conn.execute("INSERT INTO tags (id, name) VALUES (1, 'local')")
        conn.execute("INSERT INTO conversation_tags VALUES (?, 1)", (saved_id,))

    changed = _chat("saved", "Same title", 2, original="ignorededit", followup="followuporchid")
    new = _chat("new", "Same title", 2, followup="neworchid")
    path = _export(tmp_path / "fresh", changed, new, quiet, new)
    result = importer.refresh_archive(path, db_path)
    assert result.delta.as_dict() == {
        "conversations_added": 1, "conversations_updated": 1,
        "conversations_unchanged": 1, "messages_added": 2, "no_changes": False,
    }
    assert result.conversations_processed == 4
    assert importer.refresh_archive(path, db_path).delta.no_changes

    for timestamp in (1, 2, None):
        stale = _chat("saved", "Do not replace", timestamp)
        stale["is_archived"] = False
        assert importer.refresh_archive(_export(path, stale), db_path).delta.no_changes
    assert importer.refresh_archive(_export(path), db_path).delta.no_changes

    with closing(init_db(db_path)) as conn:
        row = conn.execute("SELECT * FROM conversations WHERE openai_id='saved'").fetchone()
        assert (row["id"], row["title"], row["is_favorite"], row["is_archived"]) == (
            saved_id, "Same title", 1, 1,
        )
        assert conn.execute("SELECT conversation_id FROM conversation_tags").fetchone()[0] == saved_id
        assert conn.execute("SELECT COUNT(*) FROM conversations WHERE title='Same title'").fetchone()[0] == 2
        for term in ("originalorchid", "retainedorchid", "followuporchid", "neworchid"):
            assert conn.execute("SELECT COUNT(*) FROM messages_fts WHERE messages_fts MATCH ?", (term,)).fetchone()[0] == 1


def test_refresh_rejects_bad_input_without_writes(tmp_path):
    bad = {"title": "No ID"}
    db_path = tmp_path / "index.db"
    importer.import_archive(_export(tmp_path / "baseline", _chat("saved", "Saved", 1)), db_path)
    source = _export(tmp_path / "fresh", _chat("new", "New", 2, msg="notindexed"), bad)
    with pytest.raises(importer.InvalidJSONError):
        importer.refresh_archive(source, db_path)
    with closing(init_db(db_path)) as conn:
        assert conn.execute("SELECT openai_id FROM conversations").fetchone()[0] == "saved"
        assert conn.execute("SELECT COUNT(*) FROM messages_fts WHERE messages_fts MATCH 'notindexed'").fetchone()[0] == 0


def test_refresh_rolls_back_conversations_messages_and_fts_on_write_failure(tmp_path):
    db_path = tmp_path / "index.db"
    importer.import_archive(_export(tmp_path / "baseline", _chat("saved", "Before", 1)), db_path)
    with closing(init_db(db_path)) as conn, conn:
        conn.execute("""CREATE TRIGGER fail_import BEFORE INSERT ON messages
            WHEN new.openai_id='fail' BEGIN SELECT RAISE(ABORT, 'test write failure'); END""")

    source = _export(tmp_path / "fresh", _chat("saved", "After", 2, added="uncommittedorchid"),
                     _chat("new", "New", 2, fail="failure"))
    progress = []
    with pytest.raises(importer.ImportError, match="test write failure"):
        importer.refresh_archive(source, db_path, lambda current, total: progress.append(current))
    assert progress == [1]
    with closing(init_db(db_path)) as conn:
        assert [row[0] for row in conn.execute("SELECT title FROM conversations")] == ["Before"]
        assert conn.execute("SELECT COUNT(*) FROM messages").fetchone()[0] == 0
        assert conn.execute("SELECT COUNT(*) FROM messages_fts WHERE messages_fts MATCH 'uncommittedorchid'").fetchone()[0] == 0


def test_refresh_checks_conversation_member_integrity_and_ignores_attachment_bytes(tmp_path):
    archive = tmp_path / "source.zip"
    db_path = tmp_path / "index.db"
    with ZipFile(archive, "w") as zipped:
        zipped.writestr("export/conversations.json", '[{"id":"payload_marker"}]')
        zipped.writestr("attachment.txt", "attachment_marker")
    original = archive.read_bytes()
    archive.write_bytes(original.replace(b"payload_marker", b"payload_broken"))
    with pytest.raises(importer.InvalidArchiveError, match="CRC"):
        importer.refresh_archive(archive, db_path)
    assert not db_path.exists()

    archive.write_bytes(original.replace(b"attachment_marker", b"attachment_broken"))
    assert importer.refresh_archive(archive, db_path).delta.conversations_added == 1

    archive.write_bytes(b"not a ZIP")
    with pytest.raises(importer.InvalidArchiveError, match="Cannot read archive export"):
        importer.refresh_archive(archive, db_path)


def test_refresh_quarantines_conflicting_duplicate_message_nodes(tmp_path):
    source = tmp_path / "conversations.json"
    source.write_text('''[{"id":"chat","mapping":{
        "same":{"message":{"content":{"parts":["first"]}}},
        "same":{"message":{"content":{"parts":["second"]}}}
    }}]''', encoding="utf-8")
    result = importer.refresh_archive(tmp_path, tmp_path / "index.db")
    assert result.fidelity["duplicate_keys"] == 1
    assert result.fidelity["quarantined"] == 1
    assert result.delta.conversations_added == 0


class TestImporterValidation:
    """Tests for import validation logic."""
    
    def test_find_conversations_file_valid(self, tmp_path):
        """Test finding conversations.json in valid archive."""
        # Create mock archive structure
        conversations_file = tmp_path / "conversations.json"
        conversations_file.write_text("[]")
        
        result = importer.find_conversations_file(tmp_path)
        assert result == conversations_file
    
    def test_find_conversations_file_missing(self, tmp_path):
        """Test error when conversations.json is missing."""
        with pytest.raises(importer.InvalidArchiveError, match="conversations.json not found"):
            importer.find_conversations_file(tmp_path)
    
    def test_load_conversations_valid_json(self, tmp_path):
        """Test loading valid conversations JSON."""
        conversations_file = tmp_path / "conversations.json"
        test_data = [
            {
                "id": "conv-1",
                "title": "Test Conversation",
                "create_time": 1710000000,
                "mapping": {}
            }
        ]
        conversations_file.write_text(json.dumps(test_data))
        
        result = importer.load_conversations_json(conversations_file)
        assert len(result) == 1
        assert result[0]["id"] == "conv-1"
    
    def test_load_conversations_invalid_json(self, tmp_path):
        """Test error on invalid JSON."""
        conversations_file = tmp_path / "conversations.json"
        conversations_file.write_text("not valid json {")
        
        with pytest.raises(importer.InvalidJSONError):
            importer.load_conversations_json(conversations_file)
    
    def test_load_conversations_not_array(self, tmp_path):
        """Test error when JSON is not an array."""
        conversations_file = tmp_path / "conversations.json"
        conversations_file.write_text('{"id": "test"}')
        
        with pytest.raises(importer.InvalidJSONError, match="Expected JSON array"):
            importer.load_conversations_json(conversations_file)


class TestMessageExtraction:
    """Tests for message tree traversal."""
    
    def test_extract_messages_simple(self):
        """Test extracting messages from simple mapping."""
        mapping = {
            "msg-1": {
                "id": "msg-1",
                "message": {
                    "id": "msg-1",
                    "author": {"role": "user"},
                    "content": {"parts": ["Hello"]},
                    "create_time": 1710000000
                },
                "parent": None,
                "children": ["msg-2"]
            },
            "msg-2": {
                "id": "msg-2",
                "message": {
                    "id": "msg-2",
                    "author": {"role": "assistant"},
                    "content": {"parts": ["Hi there!"]},
                    "create_time": 1710000001
                },
                "parent": "msg-1",
                "children": []
            }
        }
        
        messages = importer.extract_messages_from_mapping(mapping, conversation_db_id=1)
        assert len(messages) == 2
        assert messages[0].content == "Hello"
        assert messages[1].content == "Hi there!"
    
    def test_extract_messages_no_message_field(self):
        """Test handling of mapping entries without message field."""
        mapping = {
            "msg-1": {
                "id": "msg-1",
                "parent": None,
                "children": []
            }
        }
        
        messages = importer.extract_messages_from_mapping(mapping, conversation_db_id=1)
        assert len(messages) == 0
    
    def test_extract_messages_multipart(self):
        """Test extracting multi-part message content."""
        mapping = {
            "msg-1": {
                "id": "msg-1",
                "message": {
                    "id": "msg-1",
                    "author": {"role": "user"},
                    "content": {"parts": ["First part", "Second part"]},
                    "create_time": 1710000000
                },
                "parent": None,
                "children": []
            }
        }
        
        messages = importer.extract_messages_from_mapping(mapping, conversation_db_id=1)
        assert len(messages) == 1
        assert messages[0].content == "First part\nSecond part"

    def test_extract_messages_preserves_message_metadata(self):
        """Test extracting message metadata for later citation resolution."""
        mapping = {
            "msg-1": {
                "id": "msg-1",
                "message": {
                    "id": "msg-1",
                    "author": {"role": "assistant"},
                    "content": {"parts": ["Research \ue200cite\ue202turn1search0\ue201"]},
                    "metadata": {
                        "content_references": [
                            {
                                "matched_text": "\ue200cite\ue202turn1search0\ue201",
                                "alt": "([Example Source](https://example.com/source))",
                            }
                        ]
                    },
                    "create_time": 1710000000,
                },
                "parent": None,
                "children": [],
            }
        }

        messages = importer.extract_messages_from_mapping(mapping, conversation_db_id=1)

        assert len(messages) == 1
        assert messages[0].metadata == {
            "content_references": [
                {
                    "matched_text": "\ue200cite\ue202turn1search0\ue201",
                    "alt": "([Example Source](https://example.com/source))",
                }
            ]
        }


class TestConversationImport:
    """Tests for full conversation import."""
    
    def test_import_simple_conversation(self, tmp_path):
        """Test importing a simple conversation."""
        # Setup database
        db_path = tmp_path / "test.db"
        init_db(db_path)
        
        # Create test data
        conversation = {
            "id": "conv-test",
            "title": "Test Conversation",
            "create_time": 1710000000.0,
            "mapping": {
                "msg-1": {
                    "id": "msg-1",
                    "message": {
                        "id": "msg-1",
                        "author": {"role": "user"},
                        "content": {"parts": ["Hello, world!"]},
                        "create_time": 1710000000.0
                    },
                    "parent": None,
                    "children": []
                }
            }
        }
        
        # Import
        conn = sqlite3.connect(db_path)
        conv_db_id, msg_count = importer.insert_conversation(conn, conversation)
        conn.commit()
        
        # Verify
        cursor = conn.cursor()
        cursor.execute("SELECT openai_id, title FROM conversations WHERE openai_id = ?", ("conv-test",))
        result = cursor.fetchone()
        assert result is not None
        assert result[0] == "conv-test"
        assert result[1] == "Test Conversation"
        
        cursor.execute("SELECT COUNT(*) FROM messages WHERE conversation_id = ?", (conv_db_id,))
        count = cursor.fetchone()[0]
        assert count == 1
        
        conn.close()
    
    def test_import_idempotent(self, tmp_path):
        """Test that importing same conversation twice is idempotent."""
        db_path = tmp_path / "test.db"
        init_db(db_path)
        
        conversation = {
            "id": "conv-test",
            "title": "Test",
            "create_time": 1710000000.0,
            "mapping": {
                "msg-1": {
                    "id": "msg-1",
                    "message": {
                        "id": "msg-1",
                        "author": {"role": "user"},
                        "content": {"parts": ["Test"]},
                        "create_time": 1710000000.0
                    },
                    "parent": None,
                    "children": []
                }
            }
        }
        
        # Import twice
        conn = sqlite3.connect(db_path)
        importer.insert_conversation(conn, conversation)
        conn.commit()
        importer.insert_conversation(conn, conversation)
        conn.commit()
        
        # Verify no duplicates
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM conversations")
        conv_count = cursor.fetchone()[0]
        assert conv_count == 1
        
        cursor.execute("SELECT COUNT(*) FROM messages")
        msg_count = cursor.fetchone()[0]
        assert msg_count == 1
        
        conn.close()

    def test_import_persists_message_metadata_blob(self, tmp_path):
        """Test that imported message metadata is stored in the DB for later rendering."""
        db_path = tmp_path / "test.db"
        init_db(db_path)

        conversation = {
            "id": "conv-test",
            "title": "Test",
            "create_time": 1710000000.0,
            "mapping": {
                "msg-1": {
                    "id": "msg-1",
                    "message": {
                        "id": "msg-1",
                        "author": {"role": "assistant"},
                        "content": {"parts": ["Research \ue200cite\ue202turn1search0\ue201"]},
                        "metadata": {
                            "content_references": [
                                {
                                    "matched_text": "\ue200cite\ue202turn1search0\ue201",
                                    "alt": "([Example Source](https://example.com/source))",
                                }
                            ]
                        },
                        "create_time": 1710000000.0,
                    },
                    "parent": None,
                    "children": [],
                }
            },
        }

        conn = sqlite3.connect(db_path)
        importer.insert_conversation(conn, conversation)
        conn.commit()

        cursor = conn.cursor()
        cursor.execute("SELECT metadata FROM messages WHERE openai_id = ?", ("msg-1",))
        metadata_blob = cursor.fetchone()[0]

        assert json.loads(metadata_blob) == {
            "content_references": [
                {
                    "matched_text": "\ue200cite\ue202turn1search0\ue201",
                    "alt": "([Example Source](https://example.com/source))",
                }
            ]
        }

        conn.close()


class TestFullArchiveImport:
    """Tests for full archive import workflow."""
    
    def test_import_archive_simple(self, tmp_path):
        """Test importing a complete archive."""
        # Create archive structure
        archive_dir = tmp_path / "archive"
        archive_dir.mkdir()
        
        conversations_data = [
            {
                "id": "conv-1",
                "title": "First Chat",
                "create_time": 1710000000.0,
                "mapping": {
                    "msg-1": {
                        "id": "msg-1",
                        "message": {
                            "id": "msg-1",
                            "author": {"role": "user"},
                            "content": {"parts": ["Question"]},
                            "create_time": 1710000000.0
                        },
                        "parent": None,
                        "children": []
                    }
                }
            },
            {
                "id": "conv-2",
                "title": "Second Chat",
                "create_time": 1710000100.0,
                "mapping": {
                    "msg-2": {
                        "id": "msg-2",
                        "message": {
                            "id": "msg-2",
                            "author": {"role": "assistant"},
                            "content": {"parts": ["Answer"]},
                            "create_time": 1710000100.0
                        },
                        "parent": None,
                        "children": []
                    }
                }
            }
        ]
        
        conversations_file = archive_dir / "conversations.json"
        conversations_file.write_text(json.dumps(conversations_data))
        
        # Create database
        db_path = tmp_path / "test.db"
        
        # Import
        conv_count, msg_count = importer.import_archive(
            archive_dir,
            db_path
        )
        
        assert conv_count == 2
        assert msg_count == 2
        
        # Verify database
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        cursor.execute("SELECT COUNT(*) FROM conversations")
        assert cursor.fetchone()[0] == 2
        
        cursor.execute("SELECT COUNT(*) FROM messages")
        assert cursor.fetchone()[0] == 2
        
        conn.close()
    
    def test_import_archive_with_progress(self, tmp_path):
        """Test import with progress callback."""
        archive_dir = tmp_path / "archive"
        archive_dir.mkdir()
        
        conversations_data = [
            {
                "id": f"conv-{i}",
                "title": f"Chat {i}",
                "create_time": 1710000000.0 + i,
                "mapping": {}
            }
            for i in range(5)
        ]
        
        (archive_dir / "conversations.json").write_text(json.dumps(conversations_data))
        
        db_path = tmp_path / "test.db"
        
        # Track progress
        progress_calls = []
        def progress_callback(current: int, total: int):
            progress_calls.append((current, total))
        
        importer.import_archive(archive_dir, db_path, progress_callback)
        
        # Verify progress was reported
        assert len(progress_calls) > 0
        assert progress_calls[-1] == (5, 5)  # Final call should show 5/5




@pytest.mark.parametrize("zipped", [False, True])
def test_import_discovers_only_unambiguous_referenced_images(tmp_path, zipped):
    from chatgpt_archive.media import imported_media_dir

    chat = _chat("test", "Images", 1, one="Intro")
    content = chat["mapping"]["one"]["message"]["content"]
    for key in ("abc", "def", "missing"):
        content["parts"].append({
            "content_type": "image_asset_pointer",
            "asset_pointer": f"sediment://file_{key}",
        })
    image = b"RIFF\x08\x00\x00\x00WEBPVP8 "
    files = {
        "conversations.json": json.dumps([chat]).encode(),
        "file_abc.dat": image,
        "file_abcd.dat": image,
        "file_def.dat": image,
        "file_def-preview.webp": image,
        "file_unreferenced.dat": image,
    }
    if zipped:
        source = tmp_path / "source.zip"
        with ZipFile(source, "w") as archive:
            for name, value in files.items():
                archive.writestr(name, value)
    else:
        source = tmp_path / "export"
        source.mkdir()
        for name, value in files.items():
            (source / name).write_bytes(value)
    database = tmp_path / "copy.db"
    importer.refresh_archive(source, database)
    storage = imported_media_dir(database)
    assert [path.name for path in storage.iterdir()] == ["file_abc-imported.dat"]
    assert (storage / "file_abc-imported.dat").read_bytes() == image
    assert importer.refresh_archive(source, database).delta.no_changes
