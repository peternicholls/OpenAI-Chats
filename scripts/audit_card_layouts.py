"""Inventory card layouts in a read-only archive. Run with python -m scripts.audit_card_layouts."""

import argparse
import collections
import json
from pathlib import Path
import re
import sqlite3

from api.models.interactive import parse_checklist, parse_scenario
from chatgpt_archive.figure_layout import layout_blocks, parse_figure_layout
from chatgpt_archive.markdown_source import code_spans


def audit(database: Path) -> dict:
    chats = {}
    totals = collections.Counter()
    with sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True) as db:
        rows = db.execute(
            """SELECT c.openai_id, c.title, m.openai_id, m.content, m.is_hidden
               FROM messages m JOIN conversations c ON c.id = m.conversation_id
               WHERE m.author_role = 'assistant'
                 AND instr(lower(coalesce(m.content, '')), '<card') > 0"""
        )
        for cid, title, mid, content, hidden in rows:
            if not re.search(r"<card(?=[\s>])|</card\s*>", content, re.I):
                continue
            chat = chats.setdefault(cid, {"title": title, "messages": []})
            entry = {"id": mid, "hidden": bool(hidden), "blocks": []}
            chat["messages"].append(entry)
            spans = list(code_spans(content))
            for start, end in layout_blocks(content, spans):
                source = content[start:end]
                if not re.search(r"<card(?=[\s>])", source, re.I):
                    continue
                status = (
                    "hidden" if hidden else
                    "scenario" if parse_scenario(source) else
                    "checklist" if parse_checklist(source) else
                    "layout" if parse_figure_layout(source) else
                    "fallback"
                )
                features = [
                    name for name, marker in {
                        "repetition": "{#each", "condition": "{#if",
                        "svg": "<svg", "table": "<table", "button": "<button",
                        "image": "<AsyncImage",
                    }.items() if marker in source
                ]
                entry["blocks"].append({
                    "offset": start, "status": status, "features": features,
                })
                totals[status] += 1
    return {
        "summary": {
            "chats_with_tags": len(chats),
            "chats_with_fallback": sum(
                any(b["status"] == "fallback" for m in c["messages"] for b in m["blocks"])
                for c in chats.values()
            ),
            "blocks": dict(totals),
        },
        "chats": chats,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    result = audit(args.database)
    with args.report.open("x", encoding="utf-8") as output:
        json.dump(result, output, ensure_ascii=False, indent=2)
    print(json.dumps(result["summary"], indent=2))
