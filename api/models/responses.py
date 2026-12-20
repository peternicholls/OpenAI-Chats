"""Pydantic response models for the ChatGPT Archive API."""

from typing import Annotated, Any, Literal

from pydantic import BaseModel, Field

from api.models.chart import ChartData
from api.models.interactive import ChecklistSegment, LocationsSegment, ScenarioSegment, UsageSegment
from chatgpt_archive.gallery import Gallery


class ConversationSummary(BaseModel):
    """Conversation list item."""

    id: str = Field(..., description="OpenAI conversation ID")
    title: str | None = Field(None, description="Conversation title")
    create_time: float | None = Field(None, description="Unix timestamp")
    update_time: float | None = Field(None, description="Unix timestamp")
    has_attachments: bool = False
    message_count: int = Field(..., description="Number of messages")
    model: str | None = Field(None, description="Model used")
    tags: list[str] = Field(default_factory=list, description="Associated tags")
    is_favorite: bool = Field(False, description="Whether conversation is favorited")


class MarkdownSegment(BaseModel):
    """Markdown or plain-text prose segment."""

    kind: Literal["markdown"]
    text: str = Field(..., min_length=1, description="Markdown source text for display")
    attachment_index: None = Field(None, description="Unused for markdown segments")
    fallback_label: None = Field(None, description="Unused for markdown segments")


class AttachmentSegment(BaseModel):
    """Attachment reference segment."""

    kind: Literal["attachment"]
    text: None = Field(None, description="Unused for attachment segments")
    attachment_index: int = Field(..., ge=0, description="Index into the message attachments array")
    fallback_label: None = Field(None, description="Unused for attachment segments")


class FallbackSegment(BaseModel):
    """Readable fallback for unsupported structured content."""

    kind: Literal["fallback"]
    text: str = Field(..., min_length=1, description="Readable fallback body")
    attachment_index: None = Field(None, description="Unused for fallback segments")
    fallback_label: str = Field(..., min_length=1, description="Short fallback label")


class ThinkingSegment(BaseModel):
    """Collapsed indicator for AI reasoning/search activity."""

    kind: Literal["thinking"]
    activity_type: Literal["reasoning", "search", "both"] = Field(
        ..., description="Type of AI activity: reasoning, search, or both"
    )
    text: str | None = Field(None, description="Exported reasoning summaries, when available")
    attachment_index: None = Field(None, description="Unused for thinking segments")
    fallback_label: None = Field(None, description="Unused for thinking segments")


class ChartSegment(BaseModel):
    """A validated declarative chart at its transcript position."""

    kind: Literal["chart"]
    chart: ChartData


class FigureSegment(BaseModel):
    """Static image reconstructed from allowlisted geometry."""

    kind: Literal["figure"]
    image_url: str
    description: str
    dark_image_url: str | None = None
    spaced_url: str | None = None
    dark_spaced_url: str | None = None
    source: str | None = None


class LayoutNode(BaseModel):
    kind: Literal[
        "chart",
        "card",
        "table",
        "table-row",
        "table-cell",
        "row",
        "list",
        "list-item",
        "grid-item",
        "title",
        "badge",
        "divider",
        "spacer",
        "box",
        "grid",
        "text",
        "caption",
        "icon",
        "markdown",
        "figure",
        "unavailable",
        "image-request",
        "col",
        "button",
        "automation",
    ]
    chart: ChartData | None = None
    children: list["LayoutNode"] = Field(default_factory=list)
    text: str | None = None
    width: str | None = None
    height: str | None = None
    indent: int | None = None
    min_width: str | None = None
    clip: bool = False
    wrap: bool = False
    center: bool = False
    flex: bool = False
    icon: str | None = None
    image_url: str | None = None
    dark_image_url: str | None = None
    spaced_url: str | None = None
    dark_spaced_url: str | None = None
    source: str | None = None
    description: str | None = None
    align: str | None = None
    textalign: str | None = None
    radius: str | None = None
    color: str | None = None
    size: str | None = None
    weight: str | None = None
    background: str | None = None
    variant: Literal["outline", "ghost"] | None = None
    theme: Literal["light", "dark"] | None = None
    justify: str | None = None
    border_color: str | None = None
    border_width: int | None = None
    border: bool = False
    gap: int | None = None
    padding: int | None = None
    columns: int | None = None


class LayoutSegment(BaseModel):
    kind: Literal["layout"] = "layout"
    node: LayoutNode


class GallerySegment(BaseModel):
    kind: Literal["gallery"] = "gallery"
    gallery: Gallery
    source: str


class WritingSegment(BaseModel):
    """An archived writing block with its original draft text."""

    kind: Literal["writing"] = "writing"
    text: str


RenderSegment = Annotated[
    MarkdownSegment
    | AttachmentSegment
    | FallbackSegment
    | ThinkingSegment
    | ChecklistSegment
    | UsageSegment
    | ScenarioSegment
    | LocationsSegment
    | ChartSegment
    | FigureSegment
    | LayoutSegment
    | GallerySegment
    | WritingSegment,
    Field(discriminator="kind"),
]


class Attachment(BaseModel):
    """Resolved media attachment."""

    type: str = Field(..., description="Attachment type: image, audio, file")
    url: str | None = Field(..., description="Relative API URL to retrieve the attachment")
    filename: str = Field(..., description="Attachment filename")
    mime_type: str | None = Field(None, description="Detected MIME type")
    width: int | None = Field(None, description="Image width in pixels")
    height: int | None = Field(None, description="Image height in pixels")
    size_bytes: int | None = Field(None, description="Attachment size in bytes")
    found: bool = Field(..., description="Whether the attachment exists on disk")
    source_id: str | None = None
    original_name: str | None = None
    state: Literal["available", "missing", "conflicting", "unsupported", "quarantined"] | None = (
        None
    )
    reason: str | None = None


class TextPart(BaseModel):
    kind: Literal["text", "transcription"]
    text: str


class MediaPart(BaseModel):
    kind: Literal["image", "audio", "video", "file"]
    attachment_index: int = Field(ge=0)


class UnknownPart(BaseModel):
    kind: Literal["unknown"] = "unknown"
    source_type: str | None
    source_value: Any


TypedPart = Annotated[TextPart | MediaPart | UnknownPart, Field(discriminator="kind")]


class Citation(BaseModel):
    source_type: str
    label: str
    state: Literal["available", "missing", "unsupported"]
    url: str | None = None


class Message(BaseModel):
    """Single message in a conversation."""

    id: str = Field(..., description="OpenAI message ID")
    role: str = Field(..., description="author role: user, assistant, system, tool")
    content: str | None = Field(None, description="Message content for display")
    source_content: str | None = Field(
        None, description="Canonical text when different from display content"
    )
    create_time: float | None = Field(None, description="Unix timestamp")
    attachments: list[Attachment] = Field(
        default_factory=list, description="Resolved media attachments"
    )
    parts: list[TypedPart] = Field(default_factory=list)
    citations: list[Citation] = Field(default_factory=list)
    segments: list[RenderSegment] = Field(
        default_factory=list, description="Ordered renderable content segments"
    )


class ConversationDetail(BaseModel):
    """Full conversation with messages."""

    id: str
    title: str | None
    create_time: float | None
    update_time: float | None
    model: str | None
    message_count: int
    visible_message_count: int | None = None
    messages: list[Message]
    source_revision: str | None = None
    projection_diagnostics: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    is_favorite: bool = False


class SourceNodeSummary(BaseModel):
    id: str
    parent_id: str | None
    on_selected_path: bool
    has_message: bool


class ConversationSource(BaseModel):
    conversation_id: str
    revision: str
    revisions: list[str]
    current_node: str | None
    selected_node_ids: list[str]
    nodes: list[SourceNodeSummary]
    diagnostics: list[str]


class ConversationSourceNode(BaseModel):
    revision: str
    node: SourceNodeSummary
    message: Message | None


class AuxiliaryProvenance(BaseModel):
    export_id: str
    member: str
    record_index: int


class AuxiliaryRecord(BaseModel):
    corpus: str
    source_id: str
    revision: str
    fields: dict[str, str | int | float | bool]
    provenance: list[AuxiliaryProvenance]


class AuxiliaryRecordsPage(BaseModel):
    records: list[AuxiliaryRecord]
    next_cursor: str | None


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
    previous_period_start: str | None = Field(None, description="Start of the previous period")
    next_period_start: str | None = Field(None, description="Start of the next period")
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
    media: dict[str, int] | None = Field(None, description="Image import outcomes")
    fidelity: dict[str, int | str] | None = Field(None, description="Source preservation receipt")
    phase: str | None = Field(None, description="Active import phase")


class ErrorResponse(BaseModel):
    """Standard error response."""

    error: str = Field(..., description="Error code")
    message: str = Field(..., description="Human-readable error message")
    details: dict | None = Field(None, description="Additional context")


class HealthResponse(BaseModel):
    """Health check response."""

    status: str = "ok"
    database: str = "connected"
