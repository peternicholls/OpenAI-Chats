"""Local embedding queue and search on synthetic archive fixtures."""

from contextlib import closing
import sqlite3

import pytest

from api.services import local_embeddings as local
from chatgpt_archive.db import get_connection, run_migrations

MODEL = local.LocalModel("nomic-embed-text:latest", "revision-one")


def test_timing_upgrade_checks_columns_even_if_old_version_ids_exist():
    with closing(sqlite3.connect(":memory:")) as conn:
        conn.executescript("""CREATE TABLE schema_migrations (version INTEGER PRIMARY KEY);
            INSERT INTO schema_migrations VALUES (1), (2), (3), (4);
            CREATE TABLE local_embedding_job (completed INTEGER, timed_messages INTEGER DEFAULT 0);
            INSERT INTO local_embedding_job (completed) VALUES (32);""")
        run_migrations(conn)
        run_migrations(conn)
        assert conn.execute(
            "SELECT completed, active_seconds, active_since, timed_messages FROM local_embedding_job"
        ).fetchone() == (32, 0, None, 0)


def test_model_catalog_excludes_cloud_and_non_embedding_models(monkeypatch):
    monkeypatch.setattr(
        local,
        "_ollama_request",
        lambda *_: {
            "models": [
                {"name": MODEL.name, "digest": MODEL.digest, "capabilities": ["embedding"]},
                {
                    "name": "remote-alias:latest",
                    "digest": "cloud",
                    "remote_model": "remote",
                    "capabilities": ["embedding"],
                },
                {"name": "chat:latest", "digest": "chat", "capabilities": ["completion"]},
            ]
        },
    )
    assert local.resolve_model("nomic-embed-text") == MODEL
    with pytest.raises(local.LocalEmbeddingError, match="not an installed local embedding model"):
        local.resolve_model("remote-alias")


def test_queue_preserves_completed_batches_across_pause_stop_and_restart(
    env_with_test_db, monkeypatch
):
    clock = [100.0]
    monkeypatch.setattr(local, "time", lambda: clock[0])
    monkeypatch.setattr(local, "BATCH_SIZE", 1)
    monkeypatch.setattr(local, "resolve_model", lambda _: MODEL)
    job = local.start(MODEL, rebuild=False)
    run_id = job["run_id"]
    assert job["total"] > 2
    assert job["elapsed_seconds"] == 0 and job["eta_seconds"] is None

    def pause(*_):
        clock[0] += 2
        local.control("pause", run_id)
        return [[1.0, 0.0]]

    monkeypatch.setattr(local, "embed", pause)
    local.run(run_id)
    paused = local.get_job()
    assert (paused["status"], paused["completed"], paused["batches"]) == ("paused", 1, 1)
    assert paused["elapsed_seconds"] == 2
    assert paused["messages_per_second"] == 0.5
    assert paused["eta_seconds"] == 2 * (job["total"] - 1)
    clock[0] += 100
    assert local.get_job()["elapsed_seconds"] == 2
    with pytest.raises(local.JobConflictError):
        local.start(MODEL, rebuild=True)
    assert local.control("stop", run_id)["status"] == "stopped"

    local.control("resume", run_id)
    local.recover()
    assert (local.get_job()["status"], local.get_job()["completed"]) == ("stopped", 1)
    clock[0] += 50
    local.control("resume", run_id)

    def embed_remaining(_, texts):
        clock[0] += 4
        return [[0.0, 1.0] for _ in texts]

    monkeypatch.setattr(local, "embed", embed_remaining)
    local.run(run_id)
    complete = local.get_job()
    assert (complete["status"], complete["completed"], complete["queued_batches"]) == (
        "complete",
        job["total"],
        0,
    )
    assert complete["elapsed_seconds"] == 2 + 4 * (job["total"] - 1)
    assert complete["eta_seconds"] == 0
    assert sum(row["indexed"] for row in local.coverage(MODEL)) == job["total"]
    with closing(get_connection()) as conn:
        assert conn.execute("SELECT COUNT(*) FROM local_embeddings").fetchone()[0] == job["total"]
    assert local.start(MODEL, rebuild=False)["total"] == 0
    rerun = local.start(MODEL, rebuild=True)
    assert rerun["total"] == job["total"]
    assert rerun["run_id"] != run_id
    local.run(rerun["run_id"])
    with closing(get_connection()) as conn:
        assert conn.execute("SELECT COUNT(*) FROM local_embeddings").fetchone()[0] == job["total"]


def test_changed_model_does_not_append_incompatible_vectors(env_with_test_db, monkeypatch):
    job = local.start(MODEL, rebuild=False)
    monkeypatch.setattr(local, "resolve_model", lambda _: local.LocalModel(MODEL.name, "different"))
    local.run(job["run_id"])
    current = local.get_job()
    assert current["status"] == "error"
    assert "model changed" in current["error"]
    assert current["completed"] == 0


@pytest.mark.asyncio
async def test_local_index_and_search_use_one_model_revision(client, monkeypatch):
    monkeypatch.setattr(local, "resolve_model", lambda _: MODEL)
    monkeypatch.setattr(local, "embed", lambda _, texts: [[1.0, 0.0] for _ in texts])
    saved = await client.put(
        "/api/settings", json={"embedding_provider": "ollama", "ollama_model": MODEL.name}
    )
    assert saved.status_code == 200
    assert (
        await client.post("/api/search", json={"query": "synthetic", "search_type": "semantic"})
    ).status_code == 503
    accepted = await client.post("/api/embeddings/local/job", json={})
    assert accepted.status_code == 202
    job = (await client.get("/api/embeddings/local/job")).json()["job"]
    assert job["status"] == "complete"
    assert job["completed"] > 0

    for mode in ("semantic", "hybrid"):
        result = await client.post("/api/search", json={"query": "synthetic", "search_type": mode})
        assert result.status_code == 200, result.text
        assert result.json()["items"]
    record = (await client.get("/api/embeddings/local/coverage")).json()
    assert sum(row["indexed"] for row in record["years"]) == job["completed"]

    monkeypatch.setattr(local, "resolve_model", lambda _: local.LocalModel(MODEL.name, "different"))
    response = await client.post(
        "/api/search", json={"query": "synthetic", "search_type": "hybrid"}
    )
    assert response.status_code == 503
