"""Archive service adapter — thin wrapper around the chatgpt_archive library.

This adapter provides the API layer with access to all chatgpt_archive
functionality without duplicating business logic (per FR-012).
"""

import logging
import os
import sqlite3
import threading
from pathlib import Path
from typing import Any

from chatgpt_archive import db, importer
from chatgpt_archive import search as search_module
from api.services import local_embeddings, settings_service

logger = logging.getLogger(__name__)


# Expected schema definitions for validation
EXPECTED_SCHEMA = {
    "conversations": {
        "id": "INTEGER",
        "openai_id": "TEXT",
        "title": "TEXT",
        "create_time": "REAL",
        "update_time": "REAL",
        "model_slug": "TEXT",
    },
    "messages": {
        "id": "INTEGER",
        "conversation_id": "INTEGER",
        "openai_id": "TEXT",
        "author_role": "TEXT",
        "content": "TEXT",
        "create_time": "REAL",
    },
    "embeddings": {
        "id": "INTEGER",
        "message_id": "INTEGER",
        "embedding": "BLOB",
    },
}


def validate_schema_compatibility(conn: sqlite3.Connection) -> tuple[bool, list[str]]:
    """Validate SQLite schema has required tables and columns.

    Args:
        conn: Database connection to validate

    Returns:
        Tuple of (is_valid, list of error messages)
    """
    errors = []

    for table_name, expected_columns in EXPECTED_SCHEMA.items():
        # Check table exists
        cursor = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name=?",
            (table_name,),
        )
        if cursor.fetchone() is None:
            if table_name == "embeddings":
                # embeddings table is optional (created when first embedding is generated)
                continue
            errors.append(f"Missing required table: {table_name}")
            continue

        # Check columns exist
        cursor = conn.execute(f"PRAGMA table_info({table_name})")
        existing_columns = {row[1]: row[2].upper() for row in cursor.fetchall()}

        for col_name, _expected_type in expected_columns.items():
            if col_name not in existing_columns:
                errors.append(f"Missing column: {table_name}.{col_name}")
            # Type checking is lenient - SQLite uses type affinity
            # Just verify column exists, not strict type matching

    return len(errors) == 0, errors


# In-memory import progress state
_import_progress: dict[str, Any] = {
    "status": "idle",
    "current": 0,
    "total": 0,
    "percent": 0.0,
    "message": None,
}
_import_lock = threading.Lock()

# In-memory embedding progress state
_embedding_progress: dict[str, Any] = {
    "status": "idle",
    "current": 0,
    "total": 0,
    "percent": 0.0,
    "message": None,
}

# Cancellation flag for embedding generation (threading.Event for thread safety)
_embedding_cancelled: threading.Event = threading.Event()


def get_db_path() -> Path:
    """Get the database path from environment or default."""
    return db.get_db_path()


def _progress_state_path() -> Path:
    """Return path to the progress state persistence file."""
    return db.get_db_path().parent / "progress_state.json"


def _persist_progress_state() -> None:
    """Write current progress dicts to disk so restarts can recover last state."""
    try:
        path = _progress_state_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        import json as _json

        with open(path, "w", encoding="utf-8") as f:
            _json.dump(
                {"import": _import_progress, "embedding": _embedding_progress},
                f,
            )
    except Exception as e:
        logger.warning("Failed to persist progress state: %s", e)


def load_persisted_progress() -> None:
    """Load persisted progress state on startup.

    If any job was in 'processing' state when the server last stopped, mark it
    as 'error' (interrupted) rather than showing a misleading 'idle' status.
    Called once from the FastAPI lifespan startup handler.
    """
    global _import_progress, _embedding_progress
    import json as _json

    path = _progress_state_path()
    if not path.exists():
        return

    try:
        stored = _json.loads(path.read_text(encoding="utf-8"))
    except Exception as e:
        logger.warning("Could not load persisted progress state: %s", e)
        return

    for key, _target in (
        ("import", "_import_progress"),
        ("embedding", "_embedding_progress"),
    ):
        state = stored.get(key)
        if not isinstance(state, dict):
            continue
        if state.get("status") in ("processing", "pending"):
            state = {
                **state,
                "status": "error",
                "message": "Server restarted — job interrupted",
            }
        if key == "import":
            if state.get("status") == "complete" and "delta" not in state:
                state = _import_state("idle", message=None)
            _import_progress = state
        else:
            _embedding_progress = state

    logger.info("Loaded persisted progress state from %s", path)


def get_connection(validate: bool = True) -> sqlite3.Connection:
    """Get a database connection with schema initialized.

    Args:
        validate: Whether to validate schema compatibility (default: True).
                  Set to False for initial import operations.

    Returns:
        SQLite connection with row factory set.

    Raises:
        RuntimeError: If schema validation fails.
    """
    conn = db.init_db(get_db_path())

    if validate:
        is_valid, errors = validate_schema_compatibility(conn)
        if not is_valid:
            conn.close()
            error_msg = "Database schema incompatible: " + "; ".join(errors)
            logger.error(error_msg)
            raise RuntimeError(error_msg)

    return conn


def _load_tag_map(
    conn: sqlite3.Connection, conversation_db_ids: list[int]
) -> dict[int, list[str]]:
    """Load tags for a batch of internal conversation ids."""
    if not conversation_db_ids:
        return {}

    placeholders = ",".join("?" * len(conversation_db_ids))
    tag_map: dict[int, list[str]] = {conversation_id: [] for conversation_id in conversation_db_ids}
    tag_rows = conn.execute(
        (
            "SELECT ct.conversation_id, t.name "
            "FROM conversation_tags ct "
            "JOIN tags t ON ct.tag_id = t.id "
            f"WHERE ct.conversation_id IN ({placeholders}) "
            "ORDER BY t.name"
        ),
        conversation_db_ids,
    ).fetchall()

    for row in tag_rows:
        tag_map[row[0]].append(row[1])

    return tag_map


def _normalize_conversation_summary(
    item: dict, tag_map: dict[int, list[str]]
) -> dict:
    """Convert shared-library conversation summaries into API response summaries."""
    return {
        "id": item["openai_id"],
        "title": item["title"],
        "create_time": item["create_time"],
        "update_time": item["update_time"],
        "message_count": item["message_count"],
        "model": item.get("model"),
        "tags": tag_map.get(item["id"], []),
        "is_favorite": bool(item["is_favorite"]),
    }


def list_conversations(
    sort_by: str = "date",
    order: str = "desc",
    limit: int = 50,
    offset: int = 0,
    tag_filter: str | None = None,
) -> tuple[list[dict], int]:
    """List conversations with pagination and optional tag filtering.

    Returns:
        Tuple of (list of conversation dicts, total count).
    """
    conn = get_connection()
    try:
        if tag_filter:
            rows, total = db.list_conversations_by_tag(
                conn,
                tag_filter,
                sort_by=sort_by,
                order=order,
                limit=limit,
                offset=offset,
            )
        else:
            rows, total = db.list_conversations(
                conn, sort_by=sort_by, order=order, limit=limit, offset=offset
            )

        if not rows:
            return [], total

        # Batch-fetch all tags for returned conversations in one query (fixes N+1)
        conv_db_ids = [row["id"] for row in rows]
        placeholders = ",".join("?" * len(conv_db_ids))
        tag_map: dict[int, list[str]] = {row["id"]: [] for row in rows}
        tag_query = (
            "SELECT ct.conversation_id, t.name"  # noqa: S608
            " FROM conversation_tags ct"
            " JOIN tags t ON ct.tag_id = t.id"
            " WHERE ct.conversation_id IN (" + placeholders + ")"
            " ORDER BY t.name"
        )
        tag_rows = conn.execute(tag_query, conv_db_ids).fetchall()
        for r in tag_rows:
            tag_map[r[0]].append(r[1])

        conversations = []
        for row in rows:
            conversations.append(
                {
                    "id": row["openai_id"],
                    "title": row["title"],
                    "create_time": row["create_time"],
                    "update_time": row["update_time"],
                    "message_count": row["message_count"],
                    "model": row["model_slug"],
                    "tags": tag_map.get(row["id"], []),
                    "is_favorite": bool(row["is_favorite"]),
                }
            )
        return conversations, total
    finally:
        conn.close()


def get_conversation(conversation_id: str) -> dict | None:
    """Get a single conversation with all messages by OpenAI ID."""
    conn = get_connection()
    try:
        row = db.get_conversation_by_id(conn, conversation_id)
        if row is None:
            return None

        messages_rows = db.get_conversation_messages(conn, row["id"])
        tags = db.get_conversation_tags(conn, conversation_id)
        is_fav = bool(
            conn.execute(
                "SELECT is_favorite FROM conversations WHERE id = ?", (row["id"],)
            ).fetchone()["is_favorite"]
        )

        messages = [
            {
                "id": msg["openai_id"],
                "role": msg["author_role"],
                "content": msg["content"],
                "create_time": msg["create_time"],
            }
            for msg in messages_rows
        ]

        return {
            "id": row["openai_id"],
            "title": row["title"],
            "create_time": row["create_time"],
            "update_time": row["update_time"],
            "message_count": row["message_count"],
            "model": row["model_slug"],
            "messages": messages,
            "tags": tags,
            "is_favorite": is_fav,
        }
    finally:
        conn.close()


def delete_conversation(conversation_id: str) -> bool:
    """Delete a conversation by its OpenAI ID."""
    conn = get_connection()
    try:
        return db.delete_conversation(conn, conversation_id)
    finally:
        conn.close()


def search_conversations(
    query: str,
    from_date: str | None = None,
    to_date: str | None = None,
    limit: int = 20,
    offset: int = 0,
    search_type: str = "keyword",
    sort_by: str = "relevance",
    order: str = "desc",
) -> dict:
    """Search conversations using keyword, semantic, or hybrid search.

    Returns:
        Dict with total, items list of search results.
    """
    conn = get_connection()
    try:
        fetch_limit = limit + offset

        if search_type in ("semantic", "hybrid") and settings_service.get_setting("embedding_provider") == "ollama":
            model = local_embeddings.resolve_model(settings_service.get_setting("ollama_model"))
            indexed = conn.execute(
                "SELECT 1 FROM local_embeddings WHERE model_key=? LIMIT 1", (model.key,)
            ).fetchone()
            if not indexed:
                raise local_embeddings.LocalEmbeddingError(
                    "This Ollama model has no indexed messages. Start an indexing job in Embeddings settings."
                )
            vector = local_embeddings.embed(model, [query])[0]
            results = search_module.rank_local_embeddings(
                conn, model.key, vector, query, from_date, to_date, fetch_limit
            )
            if search_type == "hybrid":
                results = search_module.execute_hybrid_search(
                    conn, query, from_date, to_date, fetch_limit, semantic_results=results
                )
        elif search_type == "semantic":
            results = search_module.execute_semantic_search(
                conn, query, from_date=from_date, to_date=to_date, limit=fetch_limit
            )
        elif search_type == "hybrid":
            results = search_module.execute_hybrid_search(
                conn, query, from_date=from_date, to_date=to_date, limit=fetch_limit
            )
        else:
            results = search_module.execute_search(
                conn,
                query,
                from_date=from_date,
                to_date=to_date,
                limit=fetch_limit,
                sort_by=sort_by,
                order=order,
            )

        items = [
            {
                "conversation_id": r.openai_id,
                "title": r.title,
                "create_time": r.create_time,
                "update_time": getattr(r, "update_time", None),
                "match_count": r.match_count,
                "preview": r.preview,
                "relevance_score": r.relevance_score,
            }
            for r in results.results
        ]
        paged_items = items[offset : offset + limit]

        return {
            "total": results.total_results,
            "offset": offset,
            "limit": limit,
            "items": paged_items,
        }
    finally:
        conn.close()


def get_calendar_period_summary(
    period_unit: str,
    period_start: str,
    timezone_name: str,
    range_start: str | None = None,
    range_end: str | None = None,
) -> dict:
    """Return a calendar-period summary for date browsing."""
    conn = get_connection()
    try:
        return search_module.get_calendar_period_summary(
            conn,
            period_unit=period_unit,
            period_start=period_start,
            timezone_name=timezone_name,
            range_start=range_start,
            range_end=range_end,
        )
    finally:
        conn.close()


def get_conversations_for_date(
    selected_date: str,
    timezone_name: str,
    limit: int = 20,
    offset: int = 0,
) -> dict:
    """Return paginated date-browse results for a selected local day."""
    conn = get_connection()
    try:
        result = search_module.get_conversations_for_date(
            conn,
            selected_date=selected_date,
            timezone_name=timezone_name,
            limit=limit,
            offset=offset,
        )
        tag_map = _load_tag_map(conn, [item["id"] for item in result["items"]])

        return {
            **result,
            "items": [
                _normalize_conversation_summary(item, tag_map) for item in result["items"]
            ],
        }
    finally:
        conn.close()


def get_unknown_date_group(limit: int = 20, offset: int = 0) -> dict:
    """Return paginated conversations with no usable initiated date."""
    conn = get_connection()
    try:
        result = search_module.get_unknown_date_group(
            conn,
            limit=limit,
            offset=offset,
        )
        tag_map = _load_tag_map(conn, [item["id"] for item in result["items"]])

        return {
            **result,
            "items": [
                _normalize_conversation_summary(item, tag_map) for item in result["items"]
            ],
        }
    finally:
        conn.close()


def _import_state(
    status: str, *, message: str | None, current: int = 0, total: int = 0
) -> dict[str, Any]:
    percent = round(current / total * 100, 1) if total else 0.0
    return {
        "status": status,
        "current": current,
        "total": total,
        "percent": 100.0 if status == "complete" else percent,
        "message": message,
    }


def claim_import() -> dict[str, Any] | None:
    """Reserve the web import progress slot before acknowledging the upload."""
    global _import_progress
    with _import_lock:
        if _import_progress["status"] in ("pending", "processing"):
            return None
        _import_progress = _import_state("pending", message="Import queued...")
        _persist_progress_state()
        return dict(_import_progress)


def import_archive_from_zip(zip_path: str) -> None:
    """Refresh the archive and clean up the API-owned upload file."""
    global _import_progress
    _import_progress = _import_state("processing", message="Validating export...")

    def progress_callback(current: int, total: int) -> None:
        global _import_progress
        _import_progress = _import_state(
            "processing", current=current, total=total,
            message=f"Importing conversation {current}/{total}...",
        )

    try:
        result = importer.refresh_archive(Path(zip_path), get_db_path(), progress_callback)
        delta = result.delta
        count = (
            delta.conversations_added + delta.conversations_updated + delta.conversations_unchanged
        )
        message = "No changes to the archive." if delta.no_changes else "Archive refresh complete."
        finished = _import_state(
            "complete", current=count, total=count, message=message,
        )
        finished["delta"] = delta.as_dict()
    except importer.ImportError as exc:
        logger.warning("Archive refresh failed: %s", exc)
        finished = _import_state("error", message=str(exc))
    except Exception:
        logger.exception("Unexpected archive refresh failure")
        finished = _import_state(
            "error", message="Unexpected error importing the archive; see the server log."
        )
    finally:
        try:
            os.unlink(zip_path)
        except OSError as e:
            logger.warning("Failed to clean up temp file %s: %s", zip_path, e)

    with _import_lock:
        _import_progress = finished
        _persist_progress_state()


def get_import_progress() -> dict[str, Any]:
    """Get current import progress state."""
    return dict(_import_progress)


def get_all_tags() -> list[dict]:
    """Get all tags with usage counts."""
    conn = get_connection()
    try:
        return db.list_all_tags(conn)
    finally:
        conn.close()


def get_tags_for_conversation(conversation_id: str) -> list[str]:
    """Get tags for a specific conversation."""
    conn = get_connection()
    try:
        return db.get_conversation_tags(conn, conversation_id)
    finally:
        conn.close()


def add_tag_to_conversation(conversation_id: str, tag_name: str) -> bool:
    """Add a tag to a conversation."""
    conn = get_connection()
    try:
        return db.add_tag(conn, conversation_id, tag_name)
    finally:
        conn.close()


def remove_tag_from_conversation(conversation_id: str, tag_name: str) -> bool:
    """Remove a tag from a conversation."""
    conn = get_connection()
    try:
        return db.remove_tag(conn, conversation_id, tag_name)
    finally:
        conn.close()


def rename_tag(old_name: str, new_name: str) -> bool:
    """Rename a tag across all conversations.

    Returns:
        True if the tag was found and renamed, False if not found.
    """
    conn = get_connection()
    try:
        return db.rename_tag(conn, old_name, new_name)
    finally:
        conn.close()


def toggle_favorite(conversation_id: str) -> bool:
    """Toggle the favorite status of a conversation.

    Returns:
        New favorite status (True if now favorited).
    """
    conn = get_connection()
    try:
        row = db.get_conversation_by_id(conn, conversation_id)
        if row is None:
            return False

        current = conn.execute(
            "SELECT is_favorite FROM conversations WHERE id = ?", (row["id"],)
        ).fetchone()
        new_val = 0 if (current and current[0]) else 1

        conn.execute(
            "UPDATE conversations SET is_favorite = ? WHERE id = ?",
            (new_val, row["id"]),
        )
        conn.commit()
        return bool(new_val)
    finally:
        conn.close()


def list_favorites(
    sort_by: str = "date", order: str = "desc", limit: int = 50, offset: int = 0
) -> tuple[list[dict], int]:
    """List favorited conversations."""
    conn = get_connection()
    try:
        sort_map = {
            "date": "c.create_time",
            "title": "c.title",
            "messages": "message_count",
        }
        sort_column = sort_map.get(sort_by, "c.create_time")
        order_clause = "DESC" if order.lower() == "desc" else "ASC"
        null_handling = "NULLS LAST" if order_clause == "DESC" else "NULLS FIRST"

        total = conn.execute(
            "SELECT COUNT(*) FROM conversations WHERE is_favorite = 1"
        ).fetchone()[0]

        # Safe: sort_column, order_clause, null_handling are from hardcoded maps
        query = f"""
            SELECT c.id, c.openai_id, c.title, c.create_time, c.update_time,
                   c.model_slug, c.is_archived,
                   (SELECT COUNT(*) FROM messages WHERE conversation_id = c.id) as message_count
            FROM conversations c
            WHERE c.is_favorite = 1
            ORDER BY {sort_column} {order_clause} {null_handling}
            LIMIT ? OFFSET ?
        """  # noqa: S608
        rows = conn.execute(query, (limit, offset)).fetchall()

        conversations = []
        for row in rows:
            openai_id = row["openai_id"]
            tags = db.get_conversation_tags(conn, openai_id)
            conversations.append(
                {
                    "id": openai_id,
                    "title": row["title"],
                    "create_time": row["create_time"],
                    "update_time": row["update_time"],
                    "message_count": row["message_count"],
                    "model": row["model_slug"],
                    "tags": tags,
                    "is_favorite": True,
                }
            )
        return conversations, total
    finally:
        conn.close()


def export_conversation(
    conversation_id: str, format: str
) -> tuple[str | bytes, str, str]:
    """Export a conversation in the specified format.

    Returns:
        Tuple of (content, content_type, filename).
    """
    from chatgpt_archive.exporters import (
        csv_export,
        excel_export,
        json_export,
        markdown,
        yaml_export,
    )
    from chatgpt_archive.exporters import html as html_export
    from chatgpt_archive.exporters import xml_export as xml_exp

    conv_data = get_conversation(conversation_id)
    if conv_data is None:
        raise ValueError(f"Conversation {conversation_id} not found")

    # Build conversation dict and messages list for exporters
    conv_dict = {
        "id": conv_data["id"],
        "title": conv_data["title"],
        "create_time": conv_data["create_time"],
        "update_time": conv_data["update_time"],
        "model": conv_data["model"],
        "message_count": conv_data["message_count"],
    }
    messages = conv_data["messages"]
    safe_title = (
        (conv_data["title"] or "untitled").replace("/", "_").replace(" ", "_")[:50]
    )

    format_map = {
        "md": (markdown.MarkdownExporter, "text/markdown", f"{safe_title}.md"),
        "json": (json_export.JSONExporter, "application/json", f"{safe_title}.json"),
        "yaml": (yaml_export.YAMLExporter, "application/x-yaml", f"{safe_title}.yaml"),
        "html": (html_export.HTMLExporter, "text/html", f"{safe_title}.html"),
        "xml": (xml_exp.XMLExporter, "application/xml", f"{safe_title}.xml"),
        "csv": (csv_export.CSVExporter, "text/csv", f"{safe_title}.csv"),
    }

    if format == "xlsx":
        exporter = excel_export.ExcelExporter()
        content = exporter.export_bytes(conv_dict, messages)
        return (
            content,
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            f"{safe_title}.xlsx",
        )

    if format not in format_map:
        raise ValueError(f"Unsupported export format: {format}")

    exporter_cls, content_type, filename = format_map[format]
    exporter = exporter_cls()
    content = exporter.export(conv_dict, messages)
    return content, content_type, filename


def export_multiple_conversations(
    conversation_ids: list[str], format: str
) -> tuple[str | bytes, str, str]:
    """Export multiple conversations in the specified format as a combined file.

    Returns:
        Tuple of (content, content_type, filename).
    """
    from chatgpt_archive.exporters import (
        excel_export,
        markdown,
    )
    from chatgpt_archive.exporters import html as html_export
    from chatgpt_archive.exporters import xml_export as xml_exp

    if not conversation_ids:
        raise ValueError("No conversation IDs provided")

    # Collect all conversations — use a single DB connection for the entire batch
    conversations_data = []
    missing_ids = []
    conn = get_connection()
    try:
        for conv_id in conversation_ids:
            row = db.get_conversation_by_id(conn, conv_id)
            if row is None:
                missing_ids.append(conv_id)
                continue

            messages_rows = db.get_conversation_messages(conn, row["id"])
            tags = db.get_conversation_tags(conn, conv_id)
            is_fav = bool(
                conn.execute(
                    "SELECT is_favorite FROM conversations WHERE id = ?", (row["id"],)
                ).fetchone()["is_favorite"]
            )

            messages = [
                {
                    "id": msg["openai_id"],
                    "role": msg["author_role"],
                    "content": msg["content"],
                    "create_time": msg["create_time"],
                }
                for msg in messages_rows
            ]

            conversations_data.append(
                {
                    "id": row["openai_id"],
                    "title": row["title"],
                    "create_time": row["create_time"],
                    "update_time": row["update_time"],
                    "message_count": row["message_count"],
                    "model": row["model_slug"],
                    "messages": messages,
                    "tags": tags,
                    "is_favorite": is_fav,
                }
            )
    finally:
        conn.close()

    if missing_ids:
        raise ValueError(f"Conversations not found: {', '.join(missing_ids)}")

    if not conversations_data:
        raise ValueError("No valid conversations to export")

    # Build combined content based on format
    timestamp = int(conversations_data[0]["create_time"] or 0)
    filename_base = f"export_{len(conversations_data)}_conversations"

    format_info = {
        "md": ("text/markdown", f"{filename_base}.md"),
        "json": ("application/json", f"{filename_base}.json"),
        "yaml": ("application/x-yaml", f"{filename_base}.yaml"),
        "html": ("text/html", f"{filename_base}.html"),
        "xml": ("application/xml", f"{filename_base}.xml"),
        "csv": ("text/csv", f"{filename_base}.csv"),
        "xlsx": (
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            f"{filename_base}.xlsx",
        ),
    }

    if format not in format_info:
        raise ValueError(f"Unsupported export format: {format}")

    content_type, filename = format_info[format]

    # Export each conversation and combine
    if format == "json":
        import json

        combined = []
        for conv_data in conversations_data:
            conv_dict = {
                "id": conv_data["id"],
                "title": conv_data["title"],
                "create_time": conv_data["create_time"],
                "update_time": conv_data["update_time"],
                "model": conv_data["model"],
                "messages": conv_data["messages"],
            }
            combined.append(conv_dict)
        content = json.dumps(combined, indent=2, ensure_ascii=False)

    elif format == "md":
        parts = []
        exporter = markdown.MarkdownExporter()
        for conv_data in conversations_data:
            conv_dict = _build_conv_dict(conv_data)
            parts.append(exporter.export(conv_dict, conv_data["messages"]))
        content = "\n\n---\n\n".join(parts)

    elif format == "yaml":
        import yaml

        combined = []
        for conv_data in conversations_data:
            conv_dict = {
                "id": conv_data["id"],
                "title": conv_data["title"],
                "create_time": conv_data["create_time"],
                "update_time": conv_data["update_time"],
                "model": conv_data["model"],
                "messages": conv_data["messages"],
            }
            combined.append(conv_dict)
        content = yaml.dump(combined, allow_unicode=True, default_flow_style=False)

    elif format == "html":
        parts = []
        for conv_data in conversations_data:
            exporter = html_export.HTMLExporter()
            conv_dict = _build_conv_dict(conv_data)
            parts.append(exporter.export(conv_dict, conv_data["messages"]))
        content = "\n<hr/>\n".join(parts)

    elif format == "xml":
        parts = ["<?xml version='1.0' encoding='UTF-8'?>\n<conversations>"]
        for conv_data in conversations_data:
            exporter = xml_exp.XMLExporter()
            conv_dict = _build_conv_dict(conv_data)
            xml_content = exporter.export(conv_dict, conv_data["messages"])
            # Remove XML declaration from individual exports
            if xml_content.startswith("<?xml"):
                xml_content = xml_content.split("?>", 1)[-1].strip()
            parts.append(xml_content)
        parts.append("</conversations>")
        content = "\n".join(parts)

    elif format == "csv":
        import csv
        import io

        from chatgpt_archive.exporters.base import BaseExporter

        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["conversation_id", "title", "role", "content", "create_time"])
        for conv_data in conversations_data:
            for msg in conv_data["messages"]:
                writer.writerow(
                    [
                        BaseExporter.sanitize_spreadsheet_cell(conv_data["id"]),
                        BaseExporter.sanitize_spreadsheet_cell(conv_data["title"]),
                        BaseExporter.sanitize_spreadsheet_cell(msg["role"]),
                        BaseExporter.sanitize_spreadsheet_cell(msg["content"]),
                        BaseExporter.sanitize_spreadsheet_cell(
                            msg.get("create_time", "")
                        ),
                    ]
                )
        content = output.getvalue()

    elif format == "xlsx":
        # For Excel, combine all messages with conversation context
        exporter = excel_export.ExcelExporter()
        # Create combined data structure
        all_messages = []
        for conv_data in conversations_data:
            for msg in conv_data["messages"]:
                msg_with_context = dict(msg)
                msg_with_context["conversation_id"] = conv_data["id"]
                msg_with_context["conversation_title"] = conv_data["title"]
                all_messages.append(msg_with_context)
        combined_conv = {
            "id": "combined",
            "title": f"{len(conversations_data)} Conversations",
            "create_time": timestamp,
            "update_time": timestamp,
            "model": "various",
            "message_count": len(all_messages),
        }
        content = exporter.export_bytes(combined_conv, all_messages)

    return content, content_type, filename


def _build_conv_dict(conv_data: dict) -> dict:
    """Build a conversation dict for exporters."""
    return {
        "id": conv_data["id"],
        "title": conv_data["title"],
        "create_time": conv_data["create_time"],
        "update_time": conv_data["update_time"],
        "model": conv_data["model"],
        "message_count": conv_data["message_count"],
    }


def get_embedding_progress() -> dict[str, Any]:
    """Get current embedding generation progress state."""
    return dict(_embedding_progress)


def update_embedding_progress(
    status: str,
    current: int = 0,
    total: int = 0,
    message: str | None = None,
) -> None:
    """Update embedding generation progress state."""
    global _embedding_progress
    pct = (current / total * 100) if total > 0 else 0.0
    _embedding_progress = {
        "status": status,
        "current": current,
        "total": total,
        "percent": round(pct, 1),
        "message": message,
    }
    _persist_progress_state()


def reset_embedding_progress() -> None:
    """Reset embedding progress to idle state."""
    global _embedding_progress
    _embedding_progress = {
        "status": "idle",
        "current": 0,
        "total": 0,
        "percent": 0.0,
        "message": None,
    }
    _embedding_cancelled.clear()
    _persist_progress_state()


def cancel_embedding_generation() -> bool:
    """Request cancellation of embedding generation.

    Returns:
        True if cancellation was requested, False if no embedding is in progress.
    """
    if _embedding_progress.get("status") in ("processing", "pending"):
        _embedding_cancelled.set()
        return True
    return False


def is_embedding_cancelled() -> bool:
    """Check if embedding generation has been cancelled."""
    return _embedding_cancelled.is_set()


def clear_embedding_cancellation() -> None:
    """Clear the cancellation flag."""
    _embedding_cancelled.clear()
