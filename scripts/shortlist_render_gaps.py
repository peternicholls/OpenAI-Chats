"""Suggest a small, diverse set of chats for comparison with live ChatGPT."""

import argparse
import json
import sqlite3
from collections.abc import Collection
from pathlib import Path

# Signals are leads only: a tool node or missing payload need not be visible.
SIGNALS = {
    "component_markup": "instr(coalesce(m.content,''), '<Link ') > 0 OR "
    "instr(coalesce(m.content,''), '<svg') > 0 OR "
    "instr(coalesce(m.content,''), '<box ') > 0 OR "
    "instr(coalesce(m.content,''), '<Chart') > 0",
    "reference_tokens": "instr(coalesce(m.content,''), char(0xe200)) > 0 OR "
    "instr(coalesce(m.content,''), 'Reference unavailable') > 0",
    "media": "m.content_type = 'multimodal_text'",
    "search": "m.content_type IN ('tether_browsing_display','sonic_webpage','tether_quote')",
    "execution": "m.content_type IN ('execution_output','computer_output')",
}


def shortlist(database: Path, limit: int, *, excluded: Collection[str] = ()) -> list[dict]:
    if limit < 1:
        raise ValueError("limit must be positive")
    flags = ", ".join(
        f"sum(CASE WHEN {condition} THEN 1 ELSE 0 END) AS {name}"
        for name, condition in SIGNALS.items()
    )
    with sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True) as db:
        db.row_factory = sqlite3.Row
        rows = db.execute(f"""SELECT c.openai_id, c.title, c.update_time, {flags}
                FROM conversations c JOIN messages m ON m.conversation_id = c.id
                WHERE coalesce(m.is_hidden, 0) = 0
                  AND m.author_role IN ('user','assistant','tool')
                GROUP BY c.id
                ORDER BY c.update_time DESC, c.id DESC""").fetchall()
    # Give each signal a turn before taking another example of the same kind.
    buckets = {name: [row for row in rows if row[name]] for name in SIGNALS}
    selected = []
    seen = set(excluded)
    while len(selected) < limit:
        added = False
        for name, bucket in buckets.items():
            while bucket and bucket[0]["openai_id"] in seen:
                bucket.pop(0)
            if not bucket:
                continue
            row = bucket.pop(0)
            seen.add(row["openai_id"])
            selected.append(
                {
                    "title": row["title"],
                    "live_url": "https://chatgpt.com/c/" + row["openai_id"],
                    "archive_path": "/conversation/" + row["openai_id"],
                    "selected_for": name,
                    "signals": {key: row[key] for key in SIGNALS if row[key]},
                    "review_status": "needs live comparison",
                }
            )
            added = True
            if len(selected) == limit:
                break
        if not added:
            break
    return selected


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path)
    parser.add_argument("--limit", type=int, default=6)
    parser.add_argument(
        "--exclude-file",
        type=Path,
        help="Private file containing one reviewed conversation ID per line",
    )
    args = parser.parse_args()
    if args.limit < 1:
        parser.error("--limit must be positive")
    excluded = (
        set(args.exclude_file.read_text(encoding="utf-8").split()) if args.exclude_file else set()
    )
    print(
        json.dumps(
            shortlist(args.database, args.limit, excluded=excluded), indent=2, ensure_ascii=False
        )
    )
