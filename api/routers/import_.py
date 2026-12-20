"""Import and progress endpoints."""

import tempfile
import zipfile
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, File, HTTPException, UploadFile

from api.models.responses import ArchiveImportProgress
from api.services import archive_service

router = APIRouter(tags=["Import"])

CHUNK_SIZE_BYTES = 1024 * 1024


@router.post("/api/import", status_code=202, response_model_exclude_unset=True)
async def import_archive(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(..., description="ZIP file containing ChatGPT export"),
    resume: str | None = None,
) -> ArchiveImportProgress:
    """Import a ChatGPT archive from an uploaded ZIP file."""
    if not file.filename or not file.filename.lower().endswith(".zip"):
        raise HTTPException(status_code=400, detail="File must be a ZIP archive")

    tmp_path: str | None = None
    scheduled = False
    try:
        # Stream the upload to a temporary file.
        with tempfile.NamedTemporaryFile(delete=False, suffix=".zip") as tmp:
            tmp_path = tmp.name

            while True:
                chunk = await file.read(CHUNK_SIZE_BYTES)
                if not chunk:
                    break

                tmp.write(chunk)

        if not tmp_path or not zipfile.is_zipfile(tmp_path):
            raise HTTPException(
                status_code=400, detail="File must be a valid ZIP archive"
            )

        pending = archive_service.claim_import()
        if pending is None:
            raise HTTPException(
                status_code=409, detail="An archive import is already active"
            )
        background_tasks.add_task(archive_service.import_archive_from_zip, tmp_path, resume)
        scheduled = True

        return ArchiveImportProgress(**pending)
    finally:
        try:
            if tmp_path and not scheduled:
                Path(tmp_path).unlink(missing_ok=True)
        finally:
            await file.close()
