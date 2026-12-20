"""Read-only archive views."""
from contextlib import closing

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import FileResponse

from api.models.responses import AuxiliaryRecordsPage
from api.services import archive_service, media_service
from chatgpt_archive import auxiliary, sections
from chatgpt_archive.media import raster_extension

router = APIRouter(prefix="/api/archive", tags=["Archive"])


@router.get("/files")
def files() -> dict[str, int]:
    return sections.browsable_attachments(media_service.get_archive_media_dir())


@router.get("/file")
def file(name: str, preview: bool = False) -> FileResponse:
    root = media_service.get_archive_media_dir()
    if name not in sections.browsable_attachments(root):
        raise HTTPException(404, "File not listed in this export")
    try:
        path = sections.checked_file(root, name)
    except (OSError, ValueError) as exc:
        raise HTTPException(404, "File unavailable") from exc
    mime = "application/octet-stream"
    if preview:
        with path.open("rb") as stream:
            ext = raster_extension(stream.read(32))
        if ext:
            mime = "image/jpeg" if ext == "jpg" else f"image/{ext}"
        elif path.suffix.lower() in {".json", ".txt", ".md", ".csv", ".html"}:
            mime = "text/plain"
        else:
            raise HTTPException(415, "No preview available")
    return FileResponse(path, filename=path.name, media_type=mime,
                        content_disposition_type="inline" if preview else "attachment",
                        headers={"X-Content-Type-Options": "nosniff", "Cache-Control": "no-store",
                                 "Content-Security-Policy": "sandbox; default-src 'none'"})


@router.get("/codex")
def codex() -> list[dict]:
    return sections.codex_sessions(media_service.get_archive_media_dir())


@router.get("/finance")
def finance() -> list[dict]:
    return sections.finance_tables(media_service.get_archive_media_dir())


@router.get("/statistics")
def statistics(year: int | None = None) -> dict:
    with closing(archive_service.get_connection()) as conn:
        return sections.statistics(conn, year)



@router.get("/records", response_model=AuxiliaryRecordsPage)
def archive_records(
    corpus: str, cursor: int = Query(0, ge=0, le=2**63 - 1),
    limit: int = Query(30, ge=1, le=100), source_id: str | None = None,
) -> AuxiliaryRecordsPage:
    """List only reviewed fields from an explicitly supported corpus."""
    try:
        with closing(archive_service.get_connection()) as conn:
            return AuxiliaryRecordsPage(**auxiliary.list_records(
                conn, corpus, limit=limit, cursor=cursor, source_id=source_id
            ))
    except PermissionError as exc:
        raise HTTPException(403, str(exc)) from exc
