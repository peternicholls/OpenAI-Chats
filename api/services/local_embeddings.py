"""Local Ollama indexing and the persisted, single-worker batch queue."""

import logging
import math
import os
import sqlite3
from contextlib import closing
from dataclasses import dataclass
from uuid import uuid4

import httpx

from chatgpt_archive.db import get_connection, serialize_embedding

logger = logging.getLogger(__name__)
BATCH_SIZE = 32
ACTIVE = ("running", "pausing", "stopping")
RESUMABLE = ("paused", "stopped", "error")


class LocalEmbeddingError(Exception):
    """An Ollama request failed or did not return usable embeddings."""


class JobConflictError(LocalEmbeddingError):
    """The requested operation does not apply to the current job."""


@dataclass(frozen=True)
class LocalModel:
    name: str
    digest: str

    @property
    def key(self) -> str:
        return f"{self.name}@{self.digest}"


def _ollama_request(method: str, route: str, **kwargs):
    base_url = os.environ.get("OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/")
    try:
        with httpx.Client(timeout=httpx.Timeout(120, connect=5), trust_env=False) as client:
            response = client.request(method, f"{base_url}{route}", **kwargs)
            response.raise_for_status()
            return response.json()
    except httpx.HTTPStatusError as exc:
        raise LocalEmbeddingError(
            f"Ollama rejected the request (HTTP {exc.response.status_code}). "
            "Check the model and Ollama logs."
        ) from exc
    except (httpx.RequestError, httpx.InvalidURL, ValueError) as exc:
        raise LocalEmbeddingError(
            "Could not read Ollama's response. Check that local Ollama is running."
        ) from exc


def list_models() -> list[LocalModel]:
    payload = _ollama_request("GET", "/api/tags")
    rows = payload.get("models") if isinstance(payload, dict) else None
    if not isinstance(rows, list):
        raise LocalEmbeddingError("Ollama did not return a model list.")
    models = []
    for row in rows:
        if not isinstance(row, dict) or row.get("remote_model") or row.get("remote_host"):
            continue
        name, digest = row.get("name"), row.get("digest")
        capabilities = row.get("capabilities")
        if not isinstance(name, str) or not isinstance(digest, str) or not name or not digest:
            continue
        if name.endswith((":cloud", "-cloud")):
            continue
        if isinstance(capabilities, list) and "embedding" not in capabilities:
            continue
        models.append(LocalModel(name, digest))
    return sorted(models, key=lambda model: model.name)


def resolve_model(name: str) -> LocalModel:
    if ":" not in name.rsplit("/", 1)[-1]:
        name += ":latest"
    for model in list_models():
        if model.name == name:
            return model
    raise LocalEmbeddingError(
        f"{name} is not an installed local embedding model. Check your Ollama models."
    )


def embed(model: LocalModel, texts: list[str]) -> list[list[float]]:
    payload = _ollama_request(
        "POST", "/api/embed", json={"model": model.name, "input": texts, "truncate": True}
    )
    vectors = payload.get("embeddings") if isinstance(payload, dict) else None
    if not isinstance(vectors, list) or len(vectors) != len(texts):
        raise LocalEmbeddingError("Ollama returned the wrong number of embeddings.")
    normalized = []
    dimensions = None
    for vector in vectors:
        if (
            not isinstance(vector, list)
            or not vector
            or (dimensions is not None and len(vector) != dimensions)
            or any(type(value) not in (int, float) for value in vector)
        ):
            raise LocalEmbeddingError("Ollama returned invalid embedding vectors.")
        dimensions = len(vector)
        try:
            norm = math.hypot(*vector)
        except OverflowError as exc:
            raise LocalEmbeddingError("Ollama returned an unusable embedding vector.") from exc
        if not norm or not math.isfinite(norm):
            raise LocalEmbeddingError("Ollama returned an unusable embedding vector.")
        normalized.append([value / norm for value in vector])
    return normalized


def _job(conn: sqlite3.Connection) -> sqlite3.Row | None:
    return conn.execute("SELECT * FROM local_embedding_job WHERE id=1").fetchone()


def _public(row: sqlite3.Row) -> dict:
    return {
        "run_id": row["run_id"],
        "model": row["model"],
        "status": row["status"],
        "total": row["total"],
        "completed": row["completed"],
        "batches": row["batches"],
        "queued_batches": math.ceil(max(0, row["total"] - row["completed"]) / BATCH_SIZE),
        "rebuild": bool(row["rebuild"]),
        "error": row["error"],
    }


def get_job() -> dict | None:
    with closing(get_connection()) as conn:
        row = _job(conn)
        return _public(row) if row is not None else None


def _current(conn: sqlite3.Connection) -> dict:
    row = _job(conn)
    if row is None:
        raise JobConflictError("The current job could not be retrieved.")
    return _public(row)


def coverage(model: LocalModel) -> list[dict]:
    with closing(get_connection()) as conn:
        rows = conn.execute(
            """SELECT strftime('%Y', c.create_time, 'unixepoch') AS year,
                       COUNT(*) AS total, COUNT(e.message_id) AS indexed
                FROM messages m JOIN conversations c ON c.id=m.conversation_id
                LEFT JOIN local_embeddings e ON e.model_key=? AND e.message_id=m.id
                WHERE m.content != '' AND m.is_hidden = 0
                GROUP BY year ORDER BY year IS NULL, year""",
            (model.key,),
        )
        return [dict(row) for row in rows]


def start(model: LocalModel, rebuild: bool) -> dict:
    with closing(get_connection()) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        current = _job(conn)
        if current and current["status"] in (*ACTIVE, "paused"):
            raise JobConflictError("Resume or stop the current job before starting another.")
        upper, total = conn.execute(
            """SELECT COALESCE(MAX(m.id), 0), COUNT(*) FROM messages m
                LEFT JOIN local_embeddings e ON e.model_key=? AND e.message_id=m.id
                WHERE m.content != '' AND m.is_hidden = 0 AND (? OR e.message_id IS NULL)""",
            (model.key, rebuild),
        ).fetchone()
        conn.execute(
            """INSERT OR REPLACE INTO local_embedding_job
                (id, run_id, model, model_key, status, rebuild, max_id, total)
                VALUES (1, ?, ?, ?, ?, ?, ?, ?)""",
            (
                uuid4().hex,
                model.name,
                model.key,
                "running" if total else "complete",
                rebuild,
                upper,
                total,
            ),
        )
        return _current(conn)


def control(action: str, run_id: str) -> dict:
    with closing(get_connection()) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        row = _job(conn)
        if row is None or row["run_id"] != run_id:
            raise JobConflictError("Job changed. Refresh the queue and try again.")
        status = row["status"]
        if action == "pause" and status == "running":
            status = "pausing"
        elif action == "stop" and status in ("running", "pausing", "paused"):
            status = "stopped" if status == "paused" else "stopping"
        elif action == "resume" and status in RESUMABLE:
            status = "running"
        else:
            raise JobConflictError(f"Cannot {action} a job that is {status}.")
        conn.execute("UPDATE local_embedding_job SET status=?, error=NULL WHERE id=1", (status,))
        return _current(conn)


def recover() -> None:
    with closing(get_connection()) as conn, conn:
        conn.execute("""UPDATE local_embedding_job
            SET status=CASE WHEN status='pausing' THEN 'paused' ELSE 'stopped' END
            WHERE status IN ('running', 'pausing', 'stopping')""")


def run(run_id: str) -> None:
    try:
        with closing(get_connection()) as conn:
            while True:
                job = _job(conn)
                if job is None or job["run_id"] != run_id or job["status"] not in ACTIVE:
                    return
                if job["status"] != "running":
                    with conn:
                        conn.execute(
                            """UPDATE local_embedding_job
                            SET status=CASE status WHEN 'pausing' THEN 'paused' ELSE 'stopped' END
                            WHERE run_id=? AND status IN ('pausing', 'stopping')""",
                            (run_id,),
                        )
                    return
                batch = conn.execute(
                    """SELECT m.id, m.content FROM messages m
                        LEFT JOIN local_embeddings e ON e.model_key=? AND e.message_id=m.id
                        WHERE m.content != '' AND m.is_hidden = 0
                          AND m.id>? AND m.id<=? AND (? OR e.message_id IS NULL)
                        ORDER BY m.id LIMIT ?""",
                    (job["model_key"], job["last_id"], job["max_id"], job["rebuild"], BATCH_SIZE),
                ).fetchall()
                if not batch:
                    with conn:
                        conn.execute(
                            "UPDATE local_embedding_job SET status='complete', total=completed "
                            "WHERE run_id=?",
                            (run_id,),
                        )
                    return
                model = resolve_model(job["model"])
                if model.key != job["model_key"]:
                    raise LocalEmbeddingError(
                        "The model changed since this job started. "
                        "Start a new job for the installed model."
                    )
                vectors = embed(model, [row["content"] for row in batch])
                with conn:
                    saved = conn.executemany(
                        """INSERT INTO local_embeddings (model_key, message_id, embedding)
                           SELECT ?, id, ? FROM messages WHERE id=?
                           ON CONFLICT(model_key, message_id)
                           DO UPDATE SET embedding=excluded.embedding""",
                        [
                            (model.key, serialize_embedding(vector), row["id"])
                            for row, vector in zip(batch, vectors, strict=True)
                        ],
                    ).rowcount
                    conn.execute(
                        """UPDATE local_embedding_job
                           SET last_id=?, completed=completed+?, batches=batches+1
                           WHERE run_id=?""",
                        (batch[-1]["id"], saved, run_id),
                    )
    except (LocalEmbeddingError, sqlite3.Error) as exc:
        logger.warning("Local embedding job %s stopped: %s", run_id, exc)
        with closing(get_connection()) as conn, conn:
            conn.execute(
                "UPDATE local_embedding_job SET status='error', error=? WHERE run_id=?",
                (str(exc), run_id),
            )
