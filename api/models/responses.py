"""Pydantic response models for the ChatGPT Archive API."""

from pydantic import BaseModel, Field


class ConversationSummary(BaseModel):
    """Conversation list item."""

    id: str = Field(..., description="OpenAI conversation ID")
    title: str | None = Field(None, description="Conversation title")
    create_time: float | None = Field(None, description="Unix timestamp")
    update_time: float | None = Field(None, description="Unix timestamp")
    message_count: int = Field(..., description="Number of messages")
    model: str | None = Field(None, description="Model used")
    tags: list[str] = Field(default_factory=list, description="Associated tags")
    is_favorite: bool = Field(False, description="Whether conversation is favorited")


class Message(BaseModel):
    """Single message in a conversation."""

    id: str = Field(..., description="OpenAI message ID")
    role: str = Field(..., description="author role: user, assistant, system, tool")
    content: str | None = Field(None, description="Message content")
    create_time: float | None = Field(None, description="Unix timestamp")


class ConversationDetail(BaseModel):
    """Full conversation with messages."""

    id: str
    title: str | None
    create_time: float | None
    update_time: float | None
    model: str | None
    message_count: int
    messages: list[Message]
    tags: list[str] = Field(default_factory=list)
    is_favorite: bool = False


class SearchResult(BaseModel):
    """Search result item with preview."""

    conversation_id: str
    title: str | None
    create_time: float | None
    update_time: float | None = Field(None, description="Conversation last-updated time")
    match_count: int = Field(..., description="Number of matching messages")
    preview: str = Field(..., description="Snippet of matching content")
    relevance_score: float | None = Field(None, description="For semantic search")


class CalendarDayBucket(BaseModel):
    """One visible local day in the calendar response."""

    date: str = Field(..., description="Local calendar date")
    conversation_count: int = Field(..., ge=0, description="Number of conversations")
    has_conversations: bool = Field(..., description="Whether the day has results")
    is_selected: bool = Field(False, description="Whether this day is currently selected")
    is_in_range: bool = Field(False, description="Whether this day falls within the active range")


class CalendarPeriodResponse(BaseModel):
    """Calendar summary for a visible period."""

    period_unit: str = Field(..., description="month or week")
    period_start: str = Field(..., description="Inclusive period start")
    period_end: str = Field(..., description="Inclusive period end")
    timezone: str = Field(..., description="Viewer IANA timezone")
    range_start: str | None = Field(None, description="Optional filter range start")
    range_end: str | None = Field(None, description="Optional filter range end")
    days: list[CalendarDayBucket] = Field(default_factory=list)
    unknown_date_count: int = Field(..., ge=0)


class DateBrowseResponse(BaseModel):
    """Paginated conversations for a selected local day."""

    selected_date: str = Field(..., description="Selected local date")
    timezone: str = Field(..., description="Viewer IANA timezone")
    total: int
    offset: int
    limit: int
    items: list[ConversationSummary] = Field(default_factory=list)


class UnknownDateGroupResponse(BaseModel):
    """Paginated conversations with no usable initiated date."""

    label: str = Field(..., description="Display label for the unknown-date group")
    total: int
    offset: int
    limit: int
    items: list[ConversationSummary] = Field(default_factory=list)


class PaginatedResponse(BaseModel):
    """Generic paginated response wrapper."""

    total: int
    offset: int
    limit: int
    items: list


class Tag(BaseModel):
    """Tag with usage count."""

    name: str
    count: int = Field(..., description="Number of conversations with this tag")


class ImportProgress(BaseModel):
    """Real-time import progress."""

    status: str = Field(..., description="pending, processing, complete, error")
    current: int = Field(0, description="Conversations processed")
    total: int = Field(0, description="Total conversations")
    percent: float = Field(0.0, description="Completion percentage")
    message: str | None = Field(None, description="Status message")


class ImportDelta(BaseModel):
    conversations_added: int = Field(ge=0)
    conversations_updated: int = Field(ge=0)
    conversations_unchanged: int = Field(ge=0)
    messages_added: int = Field(ge=0)
    no_changes: bool


class ArchiveImportProgress(ImportProgress):
    delta: ImportDelta | None = Field(None, description="Committed changes on completion")


class ErrorResponse(BaseModel):
    """Standard error response."""

    error: str = Field(..., description="Error code")
    message: str = Field(..., description="Human-readable error message")
    details: dict | None = Field(None, description="Additional context")


class HealthResponse(BaseModel):
    """Health check response."""

    status: str = "ok"
    database: str = "connected"
