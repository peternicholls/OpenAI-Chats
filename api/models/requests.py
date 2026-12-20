"""Pydantic request models for the ChatGPT Archive API."""

from datetime import date
from typing import Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, Field, field_validator, model_validator


def _validate_date_string(value: str | None) -> str | None:
    """Validate an ISO date string in YYYY-MM-DD format."""
    if value is None:
        return value

    if date.fromisoformat(value).isoformat() != value:
        raise ValueError("Expected date in YYYY-MM-DD format")
    return value


def _validate_timezone_name(value: str) -> str:
    """Validate an IANA timezone name."""
    try:
        ZoneInfo(value)
    except ZoneInfoNotFoundError as exc:
        raise ValueError("timezone must be a valid IANA timezone") from exc
    return value


class SearchRequest(BaseModel):
    """Search query parameters."""

    query: str = Field(..., min_length=1, max_length=500, description="Search term")
    from_date: str | None = Field(None, description="ISO date or YYYY-MM-DD")
    to_date: str | None = Field(None, description="ISO date or YYYY-MM-DD")
    limit: int = Field(20, ge=1, le=100, description="Max results")
    offset: int = Field(0, ge=0, description="Pagination offset")
    search_type: str = Field("keyword", description="keyword, semantic, hybrid")
    sort_by: Literal["relevance", "initiated_date", "updated_date"] = Field(
        "relevance", description="relevance, initiated_date, updated_date"
    )
    order: Literal["asc", "desc"] = Field("desc", description="asc or desc")

    _validate_from_date = field_validator("from_date")(_validate_date_string)
    _validate_to_date = field_validator("to_date")(_validate_date_string)


class DateRangeRequest(BaseModel):
    """Inclusive local bounds shared by both date-browsing endpoints."""
    timezone: str = Field(..., description="Viewer IANA timezone")
    range_start: str | None = Field(None, description="Optional filter range start")
    range_end: str | None = Field(None, description="Optional filter range end")

    _validate_range = field_validator("range_start", "range_end")(_validate_date_string)
    _validate_timezone = field_validator("timezone")(_validate_timezone_name)

    @model_validator(mode="after")
    def validate_range_order(self) -> "DateRangeRequest":
        """Ensure the optional range is not reversed."""
        if self.range_start and self.range_end and self.range_start > self.range_end:
            raise ValueError("range_start must be on or before range_end")
        return self


class CalendarPeriodRequest(DateRangeRequest):
    """Calendar-browsing period query parameters."""

    period_unit: Literal["month", "week"] = Field(..., description="Visible period")
    period_start: str = Field(..., description="Inclusive visible period start date")
    direction: Literal["previous", "next"] | None = Field(
        None, description="Shift relative to period_start"
    )
    selected_date: str | None = Field(
        None, description="Selected local day to mark if visible and in range"
    )

    _validate_period_dates = field_validator("period_start", "selected_date")(_validate_date_string)


class DateBrowseDayRequest(DateRangeRequest):
    """Day-detail query parameters for date browsing."""

    date: str = Field(..., description="Selected local date")
    limit: int = Field(20, ge=1, le=100, description="Max results")
    offset: int = Field(0, ge=0, description="Pagination offset")

    _validate_date = field_validator("date")(_validate_date_string)


class UnknownDateBrowseRequest(BaseModel):
    """Unknown-date group pagination parameters."""

    limit: int = Field(20, ge=1, le=100, description="Max results")
    offset: int = Field(0, ge=0, description="Pagination offset")


class TagRequest(BaseModel):
    """Add/remove tag."""

    tag_name: str = Field(
        ...,
        min_length=1,
        max_length=50,
        pattern=r"^[a-zA-Z0-9_-]+$",
        description="Tag name",
    )


class ExportRequest(BaseModel):
    """Export conversation."""

    format: str = Field(..., description="md, json, yaml, html, xml, csv, xlsx")


class EmbeddingRequest(BaseModel):
    """Generate embeddings."""

    model: str = Field("text-embedding-3-small", description="OpenAI embedding model")
    batch_size: int = Field(100, ge=1, le=500, description="Messages per batch")
    estimate_only: bool = Field(False, description="Return cost estimate only")
    max_cost: float | None = Field(
        5.00,
        ge=0.0,
        le=1000.0,
        description="Maximum cost in USD (default $5.00, None=unlimited)",
    )
