"""Import and progress endpoints."""

import tempfile
import zipfile
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, File, HTTPException, UploadFile

from api.models.responses import ArchiveImportProgress
from api.services import archive_service

router = APIRouter(tags=["Import"])

# Maximum file size: 500MB
MAX_FILE_SIZE_BYTES = 500 * 1024 * 1024
CHUNK_SIZE_BYTES = 1024 * 1024


@router.post("/api/import", status_code=202, response_model_exclude_unset=True)
async def import_archive(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(..., description="ZIP file containing ChatGPT export"),
) -> ArchiveImportProgress:
    """Import a ChatGPT archive from an uploaded ZIP file."""
    if not file.filename or not file.filename.lower().endswith(".zip"):
        raise HTTPException(status_code=400, detail="File must be a ZIP archive")

    tmp_path: str | None = None
    scheduled = False
    try:
        # Save upload to temp location while enforcing a hard size limit.
        with tempfile.NamedTemporaryFile(delete=False, suffix=".zip") as tmp:
            tmp_path = tmp.name
            total_size = 0

            while True:
                chunk = await file.read(CHUNK_SIZE_BYTES)
                if not chunk:
                    break

                total_size += len(chunk)
                if total_size > MAX_FILE_SIZE_BYTES:
                    raise HTTPException(
                        status_code=413,
                        detail=(
                            f"File too large. Maximum upload size is "
                            f"{MAX_FILE_SIZE_BYTES // (1024 * 1024)}MB. "
                            f"For larger archives, use the CLI importer."
                        ),
                    )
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
        background_tasks.add_task(archive_service.import_archive_from_zip, tmp_path)
        scheduled = True

        return ArchiveImportProgress(**pending)
    finally:
        try:
            if tmp_path and not scheduled:
                Path(tmp_path).unlink(missing_ok=True)
        finally:
            await file.close()
