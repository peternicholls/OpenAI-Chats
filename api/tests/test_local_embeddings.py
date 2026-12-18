"""Local embedding queue and search on synthetic archive fixtures."""

from contextlib import closing

import pytest

from api.services import local_embeddings as local
from chatgpt_archive.db import get_connection

MODEL = local.LocalModel("nomic-embed-text:latest", "revision-one")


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
    monkeypatch.setattr(local, "BATCH_SIZE", 1)
    monkeypatch.setattr(local, "resolve_model", lambda _: MODEL)
    job = local.start(MODEL, rebuild=False)
    run_id = job["run_id"]
    assert job["total"] > 2

    def pause(*_):
        local.control("pause", run_id)
        return [[1.0, 0.0]]

    monkeypatch.setattr(local, "embed", pause)
    local.run(run_id)
    paused = local.get_job()
    assert (paused["status"], paused["completed"], paused["batches"]) == ("paused", 1, 1)
    with pytest.raises(local.JobConflictError):
        local.start(MODEL, rebuild=True)
    assert local.control("stop", run_id)["status"] == "stopped"

    local.control("resume", run_id)
    local.recover()
    assert (local.get_job()["status"], local.get_job()["completed"]) == ("stopped", 1)
    local.control("resume", run_id)
    monkeypatch.setattr(local, "embed", lambda _, texts: [[0.0, 1.0] for _ in texts])
    local.run(run_id)
    complete = local.get_job()
    assert (complete["status"], complete["completed"], complete["queued_batches"]) == (
        "complete",
        job["total"],
        0,
    )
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
