// TypeScript types matching API contracts

export interface Conversation {
    id: string;
    title: string | null;
    create_time: number | null;
    update_time: number | null;
    message_count: number;
    model: string | null;
    tags: string[];
    is_favorite: boolean;
}

export interface Message {
    id: string;
    role: "user" | "assistant" | "system" | "tool";
    content: string | null;
    create_time: number | null;
    attachments: Attachment[];
    segments?: RenderSegment[];
}

export interface MarkdownSegment {
    kind: "markdown";
    text: string;
    attachment_index: null;
    fallback_label: null;
}

export interface AttachmentSegment {
    kind: "attachment";
    text: null;
    attachment_index: number;
    fallback_label: null;
}

export interface FallbackSegment {
    kind: "fallback";
    text: string;
    attachment_index: null;
    fallback_label: string;
}

export interface ThinkingSegment {
    kind: "thinking";
    activity_type: "reasoning" | "search" | "both";
    text: null;
    attachment_index: null;
    fallback_label: null;
}

export type RenderSegment = MarkdownSegment | AttachmentSegment | FallbackSegment | ThinkingSegment;

export interface Attachment {
    type: "image" | "audio" | "file";
    url: string;
    filename: string;
    mime_type: string | null;
    width: number | null;
    height: number | null;
    size_bytes: number | null;
    found: boolean;
}

export interface ConversationDetail {
    id: string;
    title: string | null;
    create_time: number | null;
    update_time: number | null;
    model: string | null;
    message_count: number;
    visible_message_count?: number | null;
    messages: Message[];
    tags: string[];
    is_favorite: boolean;
}

export interface SearchResult {
    conversation_id: string;
    title: string | null;
    create_time: number | null;
    update_time: number | null;
    match_count: number;
    preview: string;
    relevance_score: number | null;
}

export interface PaginatedResponse<T> {
    total: number;
    offset: number;
    limit: number;
    items: T[];
}

export interface Tag {
    name: string;
    count: number;
}

export interface ImportProgress {
    status: "pending" | "processing" | "complete" | "error" | "idle" | "cancelled";
    current: number;
    total: number;
    percent: number;
    message: string | null;
}

export interface ImportDelta {
    conversations_added: number;
    conversations_updated: number;
    conversations_unchanged: number;
    messages_added: number;
    no_changes: boolean;
}

export interface ArchiveImportProgress extends ImportProgress {
    delta?: ImportDelta;
}

export interface APIError {
    error: string;
    message: string;
    details?: Record<string, unknown>;
}

export type ExportFormat = "markdown" | "json" | "yaml" | "html" | "xml" | "csv" | "excel";
export type ExportFormatCode = "md" | "json" | "yaml" | "html" | "xml" | "csv" | "xlsx";
export type SearchType = "keyword" | "semantic" | "hybrid";
export type SearchSortField = "relevance" | "initiated_date" | "updated_date";
export type SortField = "date" | "title" | "messages" | "initiated_date" | "updated_date";
export type SortOrder = "asc" | "desc";
export type CalendarPeriodUnit = "month" | "week";

export interface DateBrowseFilters {
    timezone?: string;
    startDate?: string;
    endDate?: string;
}

export interface CalendarDayBucket {
    date: string;
    conversation_count: number;
    has_conversations: boolean;
    is_selected?: boolean;
    is_in_range?: boolean;
}

export interface CalendarPeriodResponse {
    period_unit: CalendarPeriodUnit;
    period_start: string;
    period_end: string;
    timezone: string;
    range_start: string | null;
    range_end: string | null;
    days: CalendarDayBucket[];
    unknown_date_count: number;
}

export interface DateBrowseCalendarFilters {
    periodUnit: CalendarPeriodUnit;
    periodStart: string;
    timezone?: string;
    rangeStart?: string;
    rangeEnd?: string;
    enabled?: boolean;
}

export interface DateBrowseDayFilters {
    date: string;
    timezone?: string;
    limit?: number;
    offset?: number;
    enabled?: boolean;
}

export interface UnknownDateBrowseFilters {
    limit?: number;
    offset?: number;
    enabled?: boolean;
}

export interface DateBrowseResponse {
    selected_date: string;
    timezone: string;
    total: number;
    offset: number;
    limit: number;
    items: Conversation[];
}

export interface UnknownDateGroupResponse {
    label: string;
    total: number;
    offset: number;
    limit: number;
    items: Conversation[];
}

export interface SearchFilters {
    query: string;
    searchType?: SearchType;
    fromDate?: string;
    toDate?: string;
    limit?: number;
    offset?: number;
}

export interface ListFilters {
    sortBy?: SortField;
    order?: SortOrder;
    limit?: number;
    offset?: number;
    tag?: string;
}

export interface UserSettings {
    openai_api_key: string;
    default_export_format: ExportFormatCode;
    theme: "light" | "dark" | "system";
    sidebar_open: boolean;
    sidebar_collapsed: boolean;
    embedding_model: string;
    embedding_provider?: "openai" | "ollama";
    ollama_model?: string;
    items_per_page: number;
    archive_media_dir?: string | null;
    code_line_numbers: boolean;
    long_prompt_truncation: boolean;
}

export interface LocalEmbeddingJob {
    run_id: string;
    model: string;
    status: "running" | "pausing" | "paused" | "stopping" | "stopped" | "complete" | "error";
    total: number;
    completed: number;
    batches: number;
    queued_batches: number;
    elapsed_seconds?: number | null;
    messages_per_second?: number | null;
    eta_seconds?: number | null;
    timing_partial?: boolean;
    rebuild: boolean;
    error: string | null;
}

export interface LocalEmbeddingCoverage {
    model: string;
    years: { year: string | null; total: number; indexed: number }[];
}

export interface EmbeddingEstimate {
    messages_to_embed: number;
    total_characters: number;
    estimated_tokens: number;
    model: string;
    price_per_million_tokens: number;
    estimated_cost_usd: number;
    estimated_cost_display: string;
}
