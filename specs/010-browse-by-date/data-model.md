# Data Model: Browse Chats by Date

## Overview

The feature reuses the existing `conversations` records in SQLite and adds derived read models for calendar browsing, date-range narrowing, alternate date sorting, and unknown-date handling. No new persistence tables are required.

## Core Source Entity

### ConversationRecord

Represents the existing stored conversation metadata used by all browse and search flows.

| Field | Type | Source | Notes |
|-------|------|--------|-------|
| `openai_id` | string | `conversations.openai_id` | Stable user-facing identifier |
| `title` | string \| null | `conversations.title` | Shown in summaries and lists |
| `create_time` | number \| null | `conversations.create_time` | Canonical initiated timestamp for calendar placement |
| `update_time` | number \| null | `conversations.update_time` | Optional alternate recency timestamp for sort order |
| `message_count` | number | derived query | Existing summary field |
| `model_slug` | string \| null | `conversations.model_slug` | Existing summary field |
| `tags` | string[] | derived query | Existing summary field |
| `is_favorite` | boolean | `conversations.is_favorite` | Existing summary field |

**Validation rules**
- `openai_id` must remain unique and preserved from the archive.
- `create_time` may be null; null values may not be mapped to a dated calendar cell.
- `update_time` may be null; when absent, updated-date sort must fall back to deterministic null ordering rather than inferred values.

## Derived Read Models

### CalendarPeriod

Represents the currently visible window in the separate date-browsing mode.

| Field | Type | Notes |
|-------|------|-------|
| `period_unit` | enum(`month`, `week`) | Controls adjacent navigation granularity |
| `period_start` | date | Inclusive local date |
| `period_end` | date | Inclusive local date |
| `previous_period_start` | date \| null | Anchor for the adjacent earlier period |
| `next_period_start` | date \| null | Anchor for the adjacent later period |
| `timezone` | string | Viewer-local IANA timezone |
| `range_start` | date \| null | Optional inclusive local-date lower bound; null means unbounded |
| `range_end` | date \| null | Optional inclusive local-date upper bound; null means unbounded |

**Validation rules**
- `period_start <= period_end`
- `range_start <= range_end` when both are present
- At least one range bound must be present when range filtering is active; either bound may be omitted and is then unbounded.
- Supplied range bounds include the entire local calendar day in `timezone`.
- `timezone` must be a valid IANA timezone string

### CalendarDayBucket

Represents one dated cell in the calendar response.

| Field | Type | Notes |
|-------|------|-------|
| `date` | date | Local calendar day derived from `create_time` |
| `conversation_count` | number | Count of conversations initiated on that day |
| `has_conversations` | boolean | UI convenience flag |
| `is_selected` | boolean | Optional echo of current selected day |
| `is_in_range` | boolean | Optional echo of active date range |

**Validation rules**
- `conversation_count >= 0`
- `has_conversations` must equal `conversation_count > 0`

### DateBrowseResult

Represents the paginated conversation list for a selected calendar day.

| Field | Type | Notes |
|-------|------|-------|
| `selected_date` | date | Requested local calendar day |
| `timezone` | string | Viewer-local IANA timezone |
| `items` | ConversationSummary[] | Conversations for that day |
| `total` | number | Total matches for the day |
| `offset` | number | Pagination offset |
| `limit` | number | Page size |

**Validation rules**
- Only conversations whose initiated date resolves to `selected_date` may appear.
- If `selected_date` falls outside either supplied range bound, the response contains no items and `total` is zero.
- Pagination must be stable under deterministic ordering.

### UnknownDateGroup

Represents conversations that cannot be assigned a reliable initiated date.

| Field | Type | Notes |
|-------|------|-------|
| `label` | string | Fixed display label such as `Unknown date` |
| `items` | ConversationSummary[] | Conversations with null or invalid initiated timestamp |
| `total` | number | Total size of the group |
| `offset` | number | Pagination offset |
| `limit` | number | Page size |

**Validation rules**
- Members must not appear in any `CalendarDayBucket` response.
- No fallback date may be synthesized from `update_time`.
- The group remains accessible independently of a date range; `unknown_date_count` is not reduced by an active date range.

### DateSortRule

Represents the active ordering basis in non-date search modes.

| Field | Type | Notes |
|-------|------|-------|
| `sort_by` | enum(`relevance`, `initiated_date`, `updated_date`, `title`, `messages`) | Expanded from current list/search behavior |
| `order` | enum(`asc`, `desc`) | Current direction |
| `label` | string | Human-readable UI label |

**Validation rules**
- `relevance` remains valid only where semantic or keyword search returns ranked results.
- `initiated_date` and `updated_date` must be explicitly labeled in the UI and API payloads.

## Relationships

- One `CalendarPeriod` contains many `CalendarDayBucket` entries.
- One `CalendarDayBucket` can expose many `ConversationRecord` summaries through `DateBrowseResult`.
- One `UnknownDateGroup` contains `ConversationRecord` summaries excluded from dated buckets.
- One `DateSortRule` applies to either search results or general conversation lists outside the dedicated date mode.

## State Transitions

### DateBrowseState

| Event | Result |
|---|---|
| Open without saved state | Current local month, no selection |
| Select populated day | Replace range or unknown selection with that day |
| Navigate month or Today | Change visible month only, retain selection and results |
| Apply typed range | Validate bounds, replace day selection with range |
| Complete calendar range | Normalize endpoints and apply immediately |
| Clear range | Clear range and show selection instruction |
| Open unknown group | Show unknown-date results independently of range |
| Return from conversation | Restore source URL, loaded pages, expansion and scroll anchor |

Visible month, selection and range are independent state. A partially picked range is a draft and does not change the displayed results. Sidebar unknown updated timestamps belong to a final Unknown date group. Group keys use local ISO dates or an explicit unknown key.

## API Payload Notes

- `ConversationSummary` continues to expose both `create_time` and `update_time` so the client can label initiated date vs last updated date consistently.
- Calendar responses should avoid embedding full transcript content; they only need counts, dates, and paginated summaries.
- Date-range bounds are inclusive local calendar dates. A missing bound is unbounded.
- The unknown-date group should be a first-class API response rather than a special-case empty date, and remains unaffected by date-range filtering.

## Refinement presentation state

| State | Meaning |
|-------|---------|
| Visible month | Calendar navigation anchor, independent of selection |
| Selection | None, a local day, an inclusive range, or unknown date |
| Range draft | First boundary while explicit range selection is active |
| Group expansion | Per-local-date state retained during view navigation |
| Return context | Validated internal source, its URL and view position |
| Generated preview | Optional display value, unavailable until a separate backend design supplies it |

Sidebar groups use updated local dates. Date-browse groups use initiated local dates. No new persisted entity is planned.

### DateRangeResponse

The planned read model contains timezone, total, offset, limit and items. Items have valid initiated timestamps and are sorted by started time descending with a stable public ID tie breaker. Bounds are inclusive local dates converted to half-open timestamp intervals. Unknown dates remain separate.

### Navigation state

Store loaded page offsets, expanded group keys and the scroll anchor per source view in session-scoped state. The URL holds shareable date and search parameters. Restore only validated internal destinations and fall back to Conversations for direct links.
