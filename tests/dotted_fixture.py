"""Shared keyword cases for the API, CLI and browser tests."""

import json
from contextlib import closing
from pathlib import Path

from chatgpt_archive import db


def seed_keywords(path: Path) -> dict:
    cases = json.loads(Path(__file__).with_name("fixtures").joinpath("dotted.json").read_text())
    with closing(db.init_db(path)) as conn, conn:
        for key, content in cases["messages"].items():
            title = "Dotted keyword fixture" if key == "test-dot" else key
            row = conn.execute(
                "INSERT INTO conversations (openai_id, title, create_time) VALUES (?, ?, ?)",
                (key, title, 1700000000),
            )
            conn.execute(
                "INSERT INTO messages (conversation_id, openai_id, author_role, content) "
                "VALUES (?, ?, 'user', ?)",
                (row.lastrowid, f"msg-{key}", content),
            )
    return cases["queries"]
