"""Conversation CRUD endpoints."""

import logging

from fastapi import APIRouter, HTTPException, Query
from pydantic import ValidationError

from api.middleware.validation import (
    CONVERSATION_SORT_FIELDS,
    validate_conversation_id,
    validate_pagination,
    validate_sort_by,
    validate_sort_order,
)
from api.models.requests import (
    CalendarPeriodRequest,
    DateBrowseDayRequest,
    UnknownDateBrowseRequest,
)
from api.models.responses import (
    CalendarPeriodResponse,
    ConversationDetail,
    ConversationSource,
    ConversationSourceNode,
    ConversationSummary,
    DateBrowseResponse,
    PaginatedResponse,
    UnknownDateGroupResponse,
)
from api.services import archive_service
from chatgpt_archive.search import InvalidQueryError

router = APIRouter(tags=["Conversations"])
logger = logging.getLogger(__name__)

ALLOWED_SORT_FIELDS = CONVERSATION_SORT_FIELDS


@router.get("/api/conversations", response_model=PaginatedResponse)
async def list_conversations(
    sort_by: str = Query(
        "date", json_schema_extra={"enum": ALLOWED_SORT_FIELDS}
    ),
    order: str = Query("desc", json_schema_extra={"enum": ["asc", "desc"]}),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    tag: str | None = Query(None, description="Filter by tag name"),
) -> PaginatedResponse:
    """List conversations with pagination, sorting, and optional tag filtering."""
    # Apply validation
    validated_sort = validate_sort_by(sort_by, ALLOWED_SORT_FIELDS)
    validated_order = validate_sort_order(order)
    validated_offset, validated_limit = validate_pagination(offset, limit)

    try:
        conversations, total = archive_service.list_conversations(
            sort_by=validated_sort,
            order=validated_order,
            limit=validated_limit,
            offset=validated_offset,
            tag_filter=tag,
        )
        items = [ConversationSummary(**c) for c in conversations]
        return PaginatedResponse(
            total=total,
            offset=validated_offset,
            limit=validated_limit,
            items=items,
        )
    except Exception as e:
        logger.exception("Failed to list conversations")
        raise HTTPException(status_code=500, detail="Internal server error") from e


@router.get("/api/conversations/calendar", response_model=CalendarPeriodResponse)
async def get_conversation_calendar(
    period_unit: str = Query(..., json_schema_extra={"enum": ["month", "week"]}),
    period_start: str = Query(...),
    timezone: str = Query(...),
    range_start: str | None = Query(None),
    range_end: str | None = Query(None),
    direction: str | None = Query(None),
    selected_date: str | None = Query(None),
) -> CalendarPeriodResponse:
    """Return calendar day buckets for a visible local period."""
    try:
        request = CalendarPeriodRequest(
            period_unit=period_unit,
            period_start=period_start,
            timezone=timezone,
            range_start=range_start,
            range_end=range_end,
            direction=direction,
            selected_date=selected_date,
        )
    except ValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    try:
        result = archive_service.get_calendar_period_summary(
            period_unit=request.period_unit,
            period_start=request.period_start,
            timezone_name=request.timezone,
            range_start=request.range_start,
            range_end=request.range_end,
            direction=request.direction,
            selected_date=request.selected_date,
        )
        return CalendarPeriodResponse(**result)
    except InvalidQueryError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Failed to fetch conversation calendar")
        raise HTTPException(status_code=500, detail="Internal server error") from exc


@router.get("/api/conversations/by-date", response_model=DateBrowseResponse)
async def get_conversations_by_date(
    date: str = Query(...),
    timezone: str = Query(...),
    range_start: str | None = Query(None),
    range_end: str | None = Query(None),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
) -> DateBrowseResponse:
    """Return paginated conversations for one initiated-date bucket."""
    try:
        request = DateBrowseDayRequest(
            date=date,
            timezone=timezone,
            range_start=range_start,
            range_end=range_end,
            limit=limit,
            offset=offset,
        )
    except ValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    try:
        result = archive_service.get_conversations_for_date(
            selected_date=request.date,
            timezone_name=request.timezone,
            limit=request.limit,
            offset=request.offset,
            range_start=request.range_start,
            range_end=request.range_end,
        )
        return DateBrowseResponse(**result)
    except Exception as exc:
        logger.exception("Failed to fetch conversations by date")
        raise HTTPException(status_code=500, detail="Internal server error") from exc


@router.get(
    "/api/conversations/by-date/unknown", response_model=UnknownDateGroupResponse
)
async def get_unknown_date_conversations(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
) -> UnknownDateGroupResponse:
    """Return paginated conversations without a usable initiated date."""
    try:
        request = UnknownDateBrowseRequest(limit=limit, offset=offset)
    except ValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    try:
        result = archive_service.get_unknown_date_group(
            limit=request.limit,
            offset=request.offset,
        )
        return UnknownDateGroupResponse(**result)
    except Exception as exc:
        logger.exception("Failed to fetch unknown-date conversations")
        raise HTTPException(status_code=500, detail="Internal server error") from exc


@router.get("/api/conversations/{conversation_id}", response_model=ConversationDetail)
async def get_conversation(conversation_id: str) -> ConversationDetail:
    """Get a conversation by ID with all messages."""
    try:
        validated_id = validate_conversation_id(conversation_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e

    conv = archive_service.get_conversation(validated_id, include_attachments=True)
    if conv is None:
        raise HTTPException(
            status_code=404, detail=f"Conversation {conversation_id} not found"
        )
    return ConversationDetail(**conv)


@router.get("/api/conversations/{conversation_id}/source", response_model=ConversationSource)
async def get_conversation_source(conversation_id: str, revision: str | None = None) -> ConversationSource:
    """Read a retained revision's graph and selected path."""
    result = archive_service.get_conversation_source(conversation_id, revision)
    if result is None:
        raise HTTPException(status_code=404, detail="Conversation source revision unavailable")
    return ConversationSource(**result)


@router.get(
    "/api/conversations/{conversation_id}/source/nodes/{node_id}", response_model=ConversationSourceNode
)
async def get_conversation_source_node(
    conversation_id: str, node_id: str, revision: str
) -> ConversationSourceNode:
    """Read a node body from the explicitly requested revision."""
    result = archive_service.get_conversation_source_node(conversation_id, revision, node_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Conversation source node unavailable")
    return ConversationSourceNode(**result)


@router.delete("/api/conversations/{conversation_id}", status_code=204)
async def delete_conversation(conversation_id: str) -> None:
    """Delete a conversation by ID."""
    try:
        validated_id = validate_conversation_id(conversation_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e

    deleted = archive_service.delete_conversation(validated_id)
    if not deleted:
        raise HTTPException(
            status_code=404, detail=f"Conversation {conversation_id} not found"
        )
