import type { ChartData } from "../charts/types";
export type { ChartData } from "../charts/types";

// TypeScript types matching API contracts

export interface Conversation {
    has_attachments?: boolean;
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
    source_content?: string | null;
    segments?: RenderSegment[];
    parts?: TypedPart[];
    citations?: Citation[];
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
    text: string | null;
    attachment_index: null;
    fallback_label: null;
}

export interface ChartSegment {
    kind: "chart";
    chart: ChartData;
}

export interface FigureSegment {
    kind: "figure";
    image_url: string;
    description: string;
    dark_image_url?: string | null;
    spaced_url?: string | null;
    dark_spaced_url?: string | null;
    source?: string | null;
}

export interface LayoutNode {
    kind: "chart" | "card" | "table" | "table-row" | "table-cell" | "row" | "list" | "list-item" | "grid-item" | "title" | "badge" | "divider" | "spacer" | "box" | "grid" | "text" | "caption" | "icon" | "markdown" | "figure" | "unavailable" | "image-request" | "col" | "button" | "automation";
    chart?: ChartData | null;
    children?: LayoutNode[];
    text?: string | null;
    width?: string | null;
    height?: string | null;
    indent?: number | null;
    min_width?: string | null;
    clip?: boolean;
    wrap?: boolean;
    center?: boolean;
    flex?: boolean;
    icon?: string | null;
    image_url?: string | null;
    dark_image_url?: string | null;
    spaced_url?: string | null;
    dark_spaced_url?: string | null;
    source?: string | null;
    description?: string | null;
    align?: string | null;
    textalign?: string | null;
    radius?: string | null;
    color?: string | null;
    size?: string | null;
    weight?: string | null;
    background?: string | null;
    variant?: "outline" | "ghost" | null;
    theme?: "light" | "dark" | null;
    justify?: string | null;
    border_color?: string | null;
    border_width?: number | null;
    border?: boolean;
    gap?: number | null;
    padding?: number | null;
    columns?: number | null;
}

export interface LayoutSegment {
    kind: "layout";
    node: LayoutNode;
}

export interface ScenarioSegment {
    kind: "scenario";
    title: string;
    assumption: string;
    caption: string;
    initial: number;
    step: number;
    baseline: number;
    gain: number;
    source: string;
}

export interface LocationsSegment {
    kind: "locations";
    title: string;
    points: { name: string; address: string }[];
    source: string;
}

export interface WritingSegment {
    kind: "writing";
    text: string;
}

export interface GallerySegment {
    kind: "gallery";
    source: string;
    gallery: {
        title: string;
        reconstructed: boolean;
        slides: {
            label: string;
            detail: string;
            image_url: string;
            dark_image_url: string;
            observations?: import("../charts/ChartGallery").Observation[];
        }[];
    };
}

export interface UsageSegment {
    kind: "usage-filter";
    title: string;
    options: Record<string,string>;
    rows: {period:string;model:string;level:string;responses:number;tokens:number;color:string}[];
    maximum: number;
    source: string;
}

export interface ChecklistSegment {
    kind: "checklist";
    title: string;
    caption: string;
    source: string;
    selection_source: "saved" | "reply" | "none";
    items: {id: string; label: string; selection: "Done" | "Dismiss" | null}[];
}

export type RenderSegment = UsageSegment | ChecklistSegment | GallerySegment | WritingSegment | ScenarioSegment | LocationsSegment | MarkdownSegment | AttachmentSegment | FallbackSegment | ThinkingSegment | ChartSegment | FigureSegment | LayoutSegment;

export interface Attachment {
    type: "image" | "audio" | "video" | "file";
    url: string | null;
    filename: string;
    mime_type: string | null;
    width: number | null;
    height: number | null;
    size_bytes: number | null;
    found: boolean;
    source_id?: string | null;
    original_name?: string | null;
    state?: "available" | "missing" | "conflicting" | "unsupported" | "quarantined" | null;
    reason?: string | null;
}

export type TypedPart =
    | { kind: "text" | "transcription"; text: string }
    | { kind: "image" | "audio" | "video" | "file"; attachment_index: number }
    | { kind: "unknown"; source_type: string | null; source_value: unknown };

export interface Citation {
    source_type: string;
    label: string;
    state: "available" | "missing" | "unsupported";
    url: string | null;
}

export interface SourceNodeSummary {
    id: string;
    parent_id: string | null;
    has_message: boolean;
    on_selected_path: boolean;
}

export interface ConversationSource {
    conversation_id: string;
    revision: string;
    revisions: string[];
    current_node: string | null;
    selected_node_ids: string[];
    nodes: SourceNodeSummary[];
    diagnostics: string[];
}

export interface ConversationSourceNode {
    revision: string;
    node: SourceNodeSummary;
    message: Message | null;
}

export interface ConversationDetail {
    id: string;
    title: string | null;
    create_time: number | null;
    update_time: number | null;
    model: string | null;
    message_count: number;
    visible_message_count?: number | null;
    source_revision?: string | null;
    projection_diagnostics?: string[];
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

export type AuxiliaryCorpus = "library" | "codex" | "shared_conversations" | "message_feedback"
    | "group_chats" | "sites" | "conversation_summaries";

export interface AuxiliaryRecordsPage {
    records: {
        corpus: AuxiliaryCorpus;
        source_id: string;
        revision: string;
        fields: Record<string, string | number | boolean>;
        provenance: { export_id: string; member: string; record_index: number }[];
    }[];
    next_cursor: string | null;
}

export interface ArchiveImportProgress extends ImportProgress {
    delta?: ImportDelta;
    phase?: "members" | "conversations" | null;
    fidelity?: {
        source_identity: string;
        members: number;
        quarantined: number;
        unsupported: number;
        revisions_added: number;
        conflicting_revisions: number;
        auxiliary_records?: number;
    } | null;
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

export interface DateBrowseRange {
    rangeStart?: string;
    rangeEnd?: string;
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
    previous_period_start?: string | null;
    next_period_start?: string | null;
    timezone: string;
    range_start: string | null;
    range_end: string | null;
    days: CalendarDayBucket[];
    unknown_date_count: number;
}

export interface DateBrowseCalendarFilters extends DateBrowseRange {
    periodUnit: CalendarPeriodUnit;
    periodStart: string;
    timezone?: string;
    enabled?: boolean;
}

export interface DateBrowseDayFilters extends DateBrowseRange {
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
    sortBy?: SearchSortField;
    order?: SortOrder;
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
    theme: "light" | "soft" | "dark" | "system";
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

interface CodexItem {
    content?: { text?: string }[];
    output_diff?: unknown;
    files?: unknown;
    pr_title?: string;
}

export interface CodexSession {
    id: string;
    title: string;
    archived: boolean;
    turns: {
        id: string;
        role: string;
        input_items?: CodexItem[];
        output_items?: CodexItem[];
        branch_name?: string;
        turn_status?: string;
    }[];
}

export interface ArchiveStatistics {
    years: string[];
    groups: { month: string | null; model: string | null; chats: number; messages: number }[];
    replies: { model: string | null; resolved: string | null; chats: number; replies: number }[];
}

export type FinanceTable = { label: string } & (
    { error: true } | { error?: false; totals: Record<string, Record<string, string>> | null; columns: string[]; rows: Record<string, string>[] }
);
