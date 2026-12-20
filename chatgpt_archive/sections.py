"""Read data from the selected export without extracting or modifying it."""

import csv
import json
import sqlite3
from decimal import Decimal, InvalidOperation
from pathlib import Path

from chatgpt_archive.export_members import safe_member_name
from chatgpt_archive.media import asset_member_id

FINANCE = {
    "charge history.csv": "Charges",
    "payments invoices.csv": "Invoices",
    "invoice items.csv": "Invoice items",
}


def export_files(root: Path) -> dict[str, int]:
    """Use the export manifest as an allowlist, never list arbitrary host files."""
    manifest = root / "export_manifest.json"
    if not manifest.is_file() or manifest.is_symlink():
        return {}
    entries = json.loads(manifest.read_bytes())["export_files"]
    return {item["path"]: item["size_bytes"] for item in entries}


def browsable_attachments(root: Path) -> dict[str, int]:
    """Limit the legacy file view to declared attachment names."""
    result = {}
    for name, size in export_files(root).items():
        if safe_member_name(name) and asset_member_id(Path(name).name):
            try:
                checked_file(root, name)
            except FileNotFoundError:
                continue
            result[name] = size
    return result


def checked_file(root: Path, name: str) -> Path:
    """Resolve only exact, in-tree export entries."""
    if Path(name).is_absolute() or ".." in Path(name).parts:
        raise FileNotFoundError(name)
    path = root / name
    if path.resolve() != root.resolve() / name or not path.is_file():
        raise FileNotFoundError(name)
    return path


def _codex_item(item: dict) -> dict:
    fields = {
        key: item[key] for key in ("pr_title", "output_diff")
        if isinstance(item.get(key), str)
    }
    content = item.get("content")
    if isinstance(content, list):
        fields["content"] = [
            {"text": part["text"]} for part in content
            if isinstance(part, dict) and isinstance(part.get("text"), str)
        ]
    files = item.get("files")
    if isinstance(files, list):
        fields["files"] = [
            entry if isinstance(entry, str) else {
                key: entry[key] for key in ("path", "filename", "status", "patch")
                if isinstance(entry.get(key), str)
            }
            for entry in files if isinstance(entry, (str, dict))
        ]
    return fields


def codex_sessions(root: Path) -> list[dict]:
    """Keep the mounted-export reader limited to displayed session and turn fields."""
    if "codex.json" not in export_files(root):
        return []
    raw = json.loads(checked_file(root, "codex.json").read_bytes())
    if not isinstance(raw, list):
        return []
    sessions = []
    for session in raw:
        if not isinstance(session, dict) or not isinstance(session.get("id"), str):
            continue
        turns = []
        for turn in session.get("turns") or []:
            if not isinstance(turn, dict) or not isinstance(turn.get("id"), str):
                continue
            item = {key: turn[key] for key in ("id", "role", "branch_name", "turn_status")
                    if isinstance(turn.get(key), str)}
            for key in ("input_items", "output_items"):
                values = turn.get(key)
                if isinstance(values, list):
                    item[key] = [_codex_item(value) for value in values if isinstance(value, dict)]
            turns.append(item)
        sessions.append({
            "id": session["id"], "title": session.get("title") if isinstance(session.get("title"), str) else "",
            "archived": session.get("archived") is True, "turns": turns,
        })
    return sessions


def _totals(label: str, rows: list[dict]) -> dict[str, dict[str, str]]:
    """Keep currencies separate and retain the numeric units of the source CSV."""
    fields = {
        "Charges": ("amount_captured", "amount_refunded"),
        "Invoices": ("amount_paid", "tax"),
        "Invoice items": ("amount",),
    }[label]
    totals: dict[str, dict[str, Decimal]] = {}
    for row in rows:
        currency = row["currency"].strip().upper()
        if not currency:
            raise ValueError("Missing currency")
        group = totals.setdefault(currency, {})
        for field in fields:
            value = Decimal(row[field])
            if not value.is_finite():
                raise ValueError("Invalid amount")
            group[field] = group.get(field, Decimal(0)) + value
    return {currency: {k: str(v) for k, v in group.items()} for currency, group in totals.items()}


def finance_tables(root: Path) -> list[dict]:
    tables = []
    for name in export_files(root):
        path = Path(name)
        label = FINANCE.get(path.name.lower())
        if not label or not any(part.lower() in {"finance", "financial"} for part in path.parts[:-1]):
            continue
        try:
            with checked_file(root, name).open(encoding="utf-8-sig", newline="") as stream:
                reader = csv.DictReader(stream, strict=True)
                rows = list(reader)
                if not reader.fieldnames or any(None in row for row in rows):
                    raise ValueError("Invalid headers")
                try:
                    totals = _totals(label, rows)
                except (KeyError, AttributeError, ValueError, TypeError, InvalidOperation):
                    totals = None
                tables.append({"label": label, "columns": reader.fieldnames,
                               "rows": rows, "totals": totals})
        except (OSError, csv.Error, ValueError):
            tables.append({"label": label, "error": True})
    return tables


def statistics(conn: sqlite3.Connection, year: int | None) -> dict:
    """Group visible archive messages by chat start date and recorded models."""
    years = conn.execute("""
        SELECT DISTINCT strftime('%Y', create_time, 'unixepoch') AS year
        FROM conversations WHERE year IS NOT NULL ORDER BY year DESC
    """)
    chats = conn.execute("""
        SELECT strftime('%Y-%m', c.create_time, 'unixepoch') AS month,
               c.model_slug AS model, COUNT(DISTINCT c.id) AS chats, COUNT(m.id) AS messages
        FROM conversations c LEFT JOIN messages m ON m.conversation_id = c.id
            AND m.author_role IN ('user', 'assistant') AND COALESCE(m.is_hidden, 0) = 0
        WHERE ? IS NULL OR strftime('%Y', c.create_time, 'unixepoch') = ?
        GROUP BY month, c.model_slug ORDER BY month DESC
    """, (year, str(year)))
    replies = conn.execute("""
        WITH labels AS (
            SELECT m.conversation_id,
                   CASE WHEN json_valid(m.metadata) THEN json_extract(m.metadata, '$.model_slug') END AS model,
                   CASE WHEN json_valid(m.metadata) THEN json_extract(m.metadata, '$.resolved_model_slug') END AS resolved
            FROM messages m JOIN conversations c ON c.id = m.conversation_id
            WHERE m.author_role = 'assistant' AND COALESCE(m.is_hidden, 0) = 0
                AND (? IS NULL OR strftime('%Y', c.create_time, 'unixepoch') = ?)
        )
        SELECT model, resolved, COUNT(*) AS replies, COUNT(DISTINCT conversation_id) AS chats
        FROM labels GROUP BY model, resolved ORDER BY replies DESC
    """, (year, str(year)))
    return {"years": [r[0] for r in years], "groups": list(map(dict, chats)),
            "replies": list(map(dict, replies))}
