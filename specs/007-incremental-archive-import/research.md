# Research: Incremental ChatGPT Archive Import

## Export input and validation

**Decision**: Support the repository's known export format: one `conversations.json` array at the root or inside a single wrapper directory. Open and read the selected ZIP member directly, checking its integrity. Reject unreadable containers and missing, ambiguous, corrupt, or unsupported conversation payloads. Do not read or validate ancillary file contents; corruption confined to them is out of scope. Keep the web limit; the CLI accepts a local ZIP or folder.

**Rationale**: The CLI already reads extracted data and the web import finds root or wrapped JSON after unpacking. Reading only the needed payload gives both paths identical format handling without writing an extracted copy or touching unrelated user data.

**Alternatives considered**: Unpack the complete archive (unneeded I/O and temporary storage); infer formats from arbitrary payload names (risks an incomplete import being reported as success); add speculative format adapters (no supporting fixture for this plan).

## Identity, deduplication, and updates

**Decision**: Keep existing identifiers: conversation `id` or its `conversation_id` alias, and message mapping node ID scoped to the conversation. Deduplicate equivalent normalized input records; reject same-key conflicts within the export. Compare timestamps only for updating conversation metadata, not for deciding which unseen records to add.

**Rationale**: The existing importer already matches records by these identities. It allows equal timestamps to overwrite metadata, defaults a missing archive flag on refresh, and counts processed conversations rather than committed changes. Fix those behaviors without replacing local rows. Retain the existing mapping traversal and allow placeholder nodes with no message. With archived/title fields absent or null, retain stored values on update.

**Alternatives considered**: Compare archive dates or titles (misses older exports with unseen records and conflates same-title chats); replace overlapping conversations wholesale (loses history or local associations); add a message uniqueness migration (may require reconciling legacy duplicates and isn't needed for serialized imports).

## Transactions and keyword search

**Decision**: Validate before beginning the merge, then acquire the SQLite write transaction before reading stored merge state. Use one transaction for conversations, messages, and their existing FTS triggers. Publish success only after commit; fail on a write error instead of warning and continuing.

**Rationale**: The conversation ID is unique in the schema, but message uniqueness is implemented by the importer. A write lock before ID checks prevents two refreshes from both inserting the same message. Current FTS triggers index message inserts, and keyword queries join conversation rows for titles, so no index rebuild or title indexing change is necessary.

**Alternatives considered**: Per-record commits or savepoints that skip failures (violates all-or-nothing refresh); defer index updates (new messages not immediately searchable); add a second database or import ledger (not needed to report a single committed result).

## Result compatibility and privacy

**Decision**: Share a typed delta across CLI and existing web progress responses. Keep the library tuple and existing CLI JSON count meanings for valid imports; add a separate `delta` object. Keep embeddings as an explicit, separate capability, with no network access from a refresh. Web import remains single-active and local, using its existing upload and progress surfaces.

**Rationale**: Current scripts and tests rely on the processed conversation count; reinterpreting that field would break them. Progress can reach the end of processing before a commit succeeds. Keeping provisional progress separate from the committed delta avoids showing success on a rollback.

**Alternatives considered**: Rename legacy counts (breaking change); parse counts out of the terminal message (brittle); add a second command, upload API, or job store (duplicates the current flow).
