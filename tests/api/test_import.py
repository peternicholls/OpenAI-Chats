"""Tests for the import endpoint."""

import io
import zipfile

import pytest

from api.services import media_service


class TestImport:
    """Tests for POST /api/import endpoint."""

    @pytest.mark.asyncio
    async def test_pending_import_declines_another_upload(
        self, client, sample_archive_zip, monkeypatch
    ):
        from api.services import archive_service

        monkeypatch.setattr(archive_service, "_import_progress", {"status": "pending"})
        files = {"file": ("archive.zip", sample_archive_zip.read_bytes(), "application/zip")}
        response = await client.post("/api/import", files=files)
        assert response.status_code == 409

    @pytest.mark.asyncio
    async def test_import_accepts_zip_file(self, client, sample_archive_zip):
        """Test that import endpoint accepts ZIP files."""
        with open(sample_archive_zip, "rb") as f:
            files = {"file": ("archive.zip", f, "application/zip")}
            response = await client.post("/api/import", files=files)

        assert response.status_code == 202

    @pytest.mark.asyncio
    async def test_import_returns_progress_info(self, client, sample_archive_zip):
        """Test that import returns progress information."""
        with open(sample_archive_zip, "rb") as f:
            files = {"file": ("archive.zip", f, "application/zip")}
            response = await client.post("/api/import", files=files)

        data = response.json()
        # Should have status field
        assert "status" in data or "message" in data

    @pytest.mark.asyncio
    async def test_import_invalid_file_type_rejected(self, client):
        """Test that non-ZIP files are rejected."""
        content = b"This is not a zip file"
        files = {"file": ("notzip.txt", io.BytesIO(content), "text/plain")}
        response = await client.post("/api/import", files=files)

        assert response.status_code == 400

    @pytest.mark.asyncio
    async def test_import_corrupt_zip_handled(self, client):
        """Corrupt ZIP files are rejected early."""
        content = b"PK\x03\x04corrupted data"
        files = {"file": ("corrupt.zip", io.BytesIO(content), "application/zip")}
        response = await client.post("/api/import", files=files)

        assert response.status_code == 400

    @pytest.mark.asyncio
    async def test_import_empty_zip_handled(self, client, tmp_path):
        """Test that empty ZIP files are handled."""
        empty_zip = tmp_path / "empty.zip"
        with zipfile.ZipFile(empty_zip, "w"):
            pass  # Create empty zip

        with open(empty_zip, "rb") as f:
            files = {"file": ("empty.zip", f, "application/zip")}
            response = await client.post("/api/import", files=files)

        # Valid ZIP upload should be queued; processing may still error later.
        assert response.status_code == 202

    def test_persist_archive_media_copies_fixture_files(self, sample_archive_dir, tmp_path):
        destination = tmp_path / "media-store"

        media_service.persist_archive_media(sample_archive_dir, destination)

        assert (destination / "conversations.json").exists()
        assert any(destination.glob("file-*-*.pdf"))
        assert any((destination / "68e06336-bce4-8330-b350-f7a33ffac85e" / "image").iterdir())


class TestImportProgress:
    """Tests for GET /api/import/progress endpoint."""

    @pytest.mark.asyncio
    async def test_get_progress_returns_200(self, client):
        """Test that progress endpoint returns 200."""
        response = await client.get("/api/import/progress")

        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_get_progress_structure(self, client):
        """Test progress response structure."""
        response = await client.get("/api/import/progress")

        data = response.json()
        assert "status" in data



@pytest.mark.asyncio
async def test_import_exposes_same_fidelity_receipt_as_cli(client, tmp_path, sample_archive_zip):
    import json

    from click.testing import CliRunner

    from chatgpt_archive.cli import main

    source = tmp_path / "receipt.zip"
    with zipfile.ZipFile(source, "w") as archive:
        archive.writestr("conversations.json", '[{"id":"receipt"}]')
        archive.writestr("unknown.bundle", "synthetic")
    result = CliRunner().invoke(
        main, ["--db", str(tmp_path / "cli.db"), "--json", "import", str(source)]
    )
    assert result.exit_code == 0, result.output
    response = await client.post("/api/import", files={"file": ("receipt.zip", source.read_bytes())})
    assert response.status_code == 202
    progress = (await client.get("/api/import/progress")).json()
    assert progress["fidelity"] == json.loads(result.output)["fidelity"]
    assert progress["fidelity"]["unsupported"] == 1
