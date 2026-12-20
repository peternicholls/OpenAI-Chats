"""Inventory tag-like markup outside Markdown code in stored assistant messages."""

import argparse
import ast
import collections
import json
from pathlib import Path
import re
import sqlite3

from chatgpt_archive.figure_layout import _TAGS
from chatgpt_archive.markdown_source import code_spans
from chatgpt_archive.static_figure import SVG_BLOCK

ROOT = Path(__file__).resolve().parents[1]
TAG = re.compile(r"<(/?)([A-Za-z][A-Za-z0-9_.:-]*)(?=[\s/>])[^<>\n]{0,2000}>")


def supported_icons() -> set[str]:
    tree = ast.parse((ROOT / "chatgpt_archive/figure_layout.py").read_text())
    for node in ast.walk(tree):
        if isinstance(node, ast.Compare) and any(isinstance(op, ast.NotIn) for op in node.ops):
            for value in node.comparators:
                if isinstance(value, ast.Set):
                    names = {v.value for v in value.elts if isinstance(v, ast.Constant)}
                    if "check-circle-filled" in names:
                        return names
    return set()


def rendered_icons() -> set[str]:
    source = (ROOT / "web/src/components/conversations/transcriptIcons.ts").read_text()
    mapping = source.split("export const icons:", 1)[1]
    return {
        match[1] or match[2]
        for match in re.finditer(r'^    (?:"([^"]+)"|([\w-]+)):', mapping, re.M)
    }


def support(name: str) -> str:
    if name in {"Cite", "Link"}:
        return "limited reference syntax"
    if name in {"Chart", "AppBlock", "WritingBlock"}:
        return "supported block formats"
    if name == "badge":
        return "layout and limited inline syntax"
    if name == "icon":
        return "layout and limited inline syntax"
    if name.lower() in _TAGS:
        return "layout only"
    return "context dependent SVG" if name in {
        "svg", "path", "rect", "circle", "line", "g", "polyline", "text"
    } else "review context"


def inventory(database: Path) -> dict:
    tags = collections.defaultdict(lambda: {"occurrences": 0, "chats": set(), "contexts": collections.Counter()})
    icons = collections.Counter()
    known_icons = supported_icons()
    frontend_icons = rendered_icons()
    with sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True) as db:
        rows = db.execute(
            """SELECT conversation_id, content FROM messages WHERE author_role IN ('assistant','user')
               AND instr(coalesce(content,''), '<') > 0"""
        )
        for cid, content in rows:
            code = list(code_spans(content))
            svg = [m.span() for m in SVG_BLOCK.finditer(content)]
            for match in TAG.finditer(content):
                if match[1] or any(a <= match.start() < b for a, b in code):
                    continue
                name = match[2]
                context = (
                    "svg" if any(a <= match.start() < b for a, b in svg) else
                    "layout" if name.lower() in _TAGS else
                    "special" if name in {"Cite", "Link", "Chart", "AppBlock", "WritingBlock"} else
                    "other"
                )
                item = tags[name]
                item["occurrences"] += 1
                item["chats"].add(cid)
                item["contexts"][context] += 1
                if name.lower() == "icon":
                    icon = re.search(r'\bname="([^"]+)"', match[0])
                    if icon:
                        icons[icon[1]] += 1
    return {
        "tags": [
            {"tag": name, "occurrences": item["occurrences"],
             "chats": len(item["chats"]), "contexts": dict(item["contexts"]),
             "renderer_support": support(name)}
            for name, item in sorted(tags.items(), key=lambda x: -x[1]["occurrences"])
        ],
        "icons": [
            {"name": name, "occurrences": count, "in_layout_icon_set": name in known_icons,
             "in_frontend_icon_set": name in frontend_icons}
            for name, count in icons.most_common()
        ],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path)
    parser.add_argument("--report", required=True, type=Path)
    args = parser.parse_args()
    result = inventory(args.database)
    with args.report.open("x", encoding="utf-8") as output:
        json.dump(result, output, indent=2)
    print(f"{len(result['tags'])} tag names and {len(result['icons'])} icon names")
