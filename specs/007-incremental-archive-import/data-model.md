# Data Model: Incremental ChatGPT Archive Import

## Export snapshot

- One read-only input path: ZIP or extracted directory. Exactly one supported conversation payload at the root or in a single wrapper directory; a valid empty array is allowed. Validate container readability and the selected ZIP member's integrity, not the contents of ignored members.
- Normalize each record to the fields consumed by the importer. Require a usable original ID, an object-shaped mapping when present, and valid types for consumed metadata and message fields. Retain supported null/absent optional values, non-message structural nodes, and valid branching; do not require all parent IDs to correspond to stored message rows.
- Preserve the distinction between missing and explicit values on update (e.g. `is_archived: false` is meaningful). Null optional metadata carries no replacement value. Distinguish empty export from unreadable/missing payload.
- Compare duplicate identifiers within the input before touching the database. Equal normalized copies collapse; differing metadata or message data for the same normalized key is an input error. In a ZIP, multiple candidate conversation entries are invalid, including duplicate member names.

## Conversation and message

| Entity | Match key | Write rule |
|---|---|---|
| Conversation | Original conversation ID | Insert if absent. Otherwise retain the internal row ID and local organization. Update supplied export-owned metadata, including the new update time, only if the incoming known update time is strictly newer or the stored time is unknown. Use the current fallback title rule for a new untitled chat. |
| Message | Internal conversation ID plus original mapping node ID | Insert if unseen. Existing content and parent linkage are never overwritten. Keep records missing from the input. |
| Tags, favorites, attachments, embeddings | Existing local relationships | Do not delete, replace, or regenerate during refresh. |

No schema change. Open one write transaction before reading merge state; insert/update in place and commit once. FTS5 message trigger changes are part of the same transaction. The rollback guarantee concerns archive data and its index; standard non-destructive database bootstrap remains separate.

## Import result

| Field | Meaning |
|---|---|
| `conversations_added` | Unique input conversations not previously stored. |
| `conversations_updated` | Unique pre-existing input conversations that gained messages or had stored metadata changed. |
| `conversations_unchanged` | Unique matched input conversations with no stored change; excludes database-only conversations. |
| `messages_added` | Newly committed messages across both new and existing conversations. |
| `no_changes` | True only when added and updated conversation counts and added message count are zero. |

The three conversation counters partition the unique validated input. The legacy processed count keeps its raw validated input count meaning; it can differ from the sum when equivalent input copies are collapsed. `messages_imported` remains an alias for `messages_added`. Progress is provisional: `pending` → `processing` → `complete` (committed delta, including no-op) or `error` (reason, no delta). Invalid inputs can fail before processing starts. A failed API request at upload validation has no background job.

On startup, restore a pre-delta `complete` snapshot without a `delta` as `idle` with zero progress (`current`, `total`, and `percent`) and no delta. This describes an unavailable historical result, not a zero-change import. Polling and SSE expose that same normalized state. Leave embedding progress recovery unchanged.
