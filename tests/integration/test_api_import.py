"""Integration tests for the import API endpoints (T247-T250)."""

import io
import json
import zipfile

import pytest


def _zip_with_payload(payload):
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, "w") as zipped:
        zipped.writestr("export/conversations.json", json.dumps(payload))
    return archive.getvalue()


@pytest.mark.asyncio
async def test_refresh_endpoint_reports_committed_delta_and_indexes_messages(client):
    payload = [{"id": "refresh-test", "title": "Refresh", "mapping": {
        "new": {"message": {"content": {"parts": ["refreshorchid"]}}},
    }}]
    files = {"file": ("archive.zip", _zip_with_payload(payload), "application/zip")}
    queued = await client.post("/api/import", files=files)
    assert queued.status_code == 202
    assert queued.json()["status"] == "pending"
    assert "delta" not in queued.json()

    progress = (await client.get("/api/import/progress")).json()
    assert progress["status"] == "complete"
    assert progress["delta"] == {
        "conversations_added": 1, "conversations_updated": 0,
        "conversations_unchanged": 0, "messages_added": 1, "no_changes": False,
    }
    stream = await client.get("/api/import/progress/stream")
    assert json.loads(stream.text.removeprefix("data: ").strip()) == progress
    detail = await client.get("/api/conversations/refresh-test")
    assert detail.status_code == 200, detail.text
    assert "refreshorchid" in detail.text
    search = await client.post("/api/search", json={"query": "refreshorchid", "search_type": "keyword"})
    assert search.status_code == 200, search.text
    assert "refresh-test" in search.text

    assert (await client.post("/api/import", files=files)).status_code == 202
    repeat = (await client.get("/api/import/progress")).json()
    assert repeat["delta"]["no_changes"] is True
    assert repeat["delta"]["conversations_unchanged"] == 1

    bad_files = {"file": ("archive.zip", _zip_with_payload([*payload, None]), "application/zip")}
    assert (await client.post("/api/import", files=bad_files)).status_code == 202
    failed = (await client.get("/api/import/progress")).json()
    assert failed["status"] == "error"
    assert "record 2" in failed["message"]
    assert "delta" not in failed
    stream = await client.get("/api/import/progress/stream")
    assert json.loads(stream.text.removeprefix("data: ").strip()) == failed


class TestImportValidZip:
    """API-IMP-001: test_import_valid_zip."""

    @pytest.mark.asyncio
    async def test_import_valid_zip(self, client, sample_archive_zip):
        """Uploading a valid archive ZIP returns 202 and starts processing."""
        with open(sample_archive_zip, "rb") as f:
            response = await client.post(
                "/api/import",
                files={"file": ("archive.zip", f, "application/zip")},
            )

        assert response.status_code in (200, 202)


class TestImportInvalidFile:
    """API-IMP-002: test_import_invalid_file."""

    @pytest.mark.asyncio
    async def test_import_invalid_file(self, client):
        """Uploading a non-ZIP file returns 400."""
        fake_content = b"this is not a zip file"
        response = await client.post(
            "/api/import",
            files={"file": ("archive.txt", io.BytesIO(fake_content), "text/plain")},
        )

        assert response.status_code == 400


class TestImportProgress:
    """API-IMP-003: test_import_progress."""

    @pytest.mark.asyncio
    async def test_import_progress(self, client):
        """The import progress endpoint returns a valid progress object."""
        response = await client.get("/api/import/progress")

        assert response.status_code == 200
        data = response.json()
        assert "status" in data


class TestImportCorruptedZip:
    """API-IMP-004: test_import_corrupted_zip."""

    @pytest.mark.asyncio
    async def test_import_corrupted_zip(self, client):
        """Uploading a corrupted ZIP file is accepted (202) for async processing.

        The import is handled asynchronously; corruption is detected during
        extraction, not at upload time, so the API responds with 202 Accepted.
        """
        corrupted = b"PK\x03\x04" + b"\x00" * 50  # ZIP magic but invalid content
        response = await client.post(
            "/api/import",
            files={"file": ("broken.zip", io.BytesIO(corrupted), "application/zip")},
        )

        # 202 = queued for async processing; error surfaces via /api/import/progress
        assert response.status_code in (202, 400)
