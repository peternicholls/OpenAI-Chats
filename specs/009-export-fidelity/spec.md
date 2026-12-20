# Feature Specification: Export Fidelity

**Feature Branch**: `009-export-fidelity`  
**Created**: 2026-12-20  
**Status**: Draft  
**Input**: Preserve and reconcile the full downloaded ChatGPT export, render structured conversations faithfully, and retain auxiliary records.

## User Scenarios & Testing

### User Story 1 - Preserve a new export (Priority: P1)

An archive owner imports a ZIP or extracted export and can recover every
source record and file, including fields the application does not understand.
A repeat import identifies the same revision without duplicating it.

**Why this priority**: Every later view depends on retaining the original data.

**Independent Test**: Import a synthetic export with unknown fields, structural
nodes, multiple branches and auxiliary files into a disposable store. Compare
the preserved contents and hashes with the source, then import it again.

**Acceptance Scenarios**

1. **Given** a split export, **When** imported, **Then** all conversation
   records, nodes, metadata and auxiliary members remain recoverable.
2. **Given** an identical export, **When** imported again, **Then** no
   duplicate revision or file is created.
3. **Given** a changed record with the same ID, **When** imported, **Then** both
   revisions remain identifiable and the difference is reported.

### User Story 2 - Reconcile the existing archive (Priority: P1)

An owner compares a downloaded export against the existing archive and reviews
missing, equal and conflicting fields before choosing a scoped backfill.

**Why this priority**: Existing conversations contain incomplete source data.

**Independent Test**: Run a dry run against an old synthetic database, then
apply a reviewed plan to a disposable copy and compare receipts and records.

**Acceptance Scenarios**

1. **Given** old rows without structured payloads, **When** inventoried, **Then**
   the report identifies recoverable fields by conversation and node ID.
2. **Given** conflicting revisions or duplicate IDs, **When** applying a plan,
   **Then** conflicts remain unchanged and receive explicit reasons.
3. **Given** an interrupted or repeated run, **When** resumed, **Then** completed
   changes are recognized and a receipt identifies each change and its backup.

### User Story 3 - Read the selected conversation path (Priority: P2)

An owner opens a conversation and sees the saved path in order, including
supported multimodal parts and citations. Retained branches remain available
for inspection.

**Why this priority**: Stored fidelity must be visible in the transcript.

**Independent Test**: Render a synthetic tree with edited messages, a missing
current node, citations and mixed parts through the API and browser.

**Acceptance Scenarios**

1. **Given** a valid current node, **When** opened, **Then** only its ancestor
   path appears in the normal transcript, in root to leaf order.
2. **Given** an invalid or missing current node, **When** opened, **Then** a
   deterministic fallback and a visible diagnostic are provided.
3. **Given** supported and unknown parts, **When** displayed, **Then** supported
   parts retain their order and unknown parts have an inspectable fallback.
4. **Given** a retained alternate branch, **When** inspected, **Then** its
   relationship to the selected path is clear.

### User Story 4 - Find source files and citations (Priority: P2)

An owner can locate an attachment or cited source using its original name and
provenance, and see an explicit reason when its bytes are unavailable.

**Why this priority**: File and citation context is essential to interpreting
multimodal messages.

**Independent Test**: Import synthetic files with mapped names, references,
missing bytes and conflicting IDs and inspect the API and viewer.

**Acceptance Scenarios**

1. **Given** an unambiguous referenced file, **When** imported, **Then** its
   original name, type, hash and message associations are retained.
2. **Given** conflicting file IDs or unsafe paths, **When** processed, **Then**
   the original data is preserved for review and no unsafe file is served.
3. **Given** missing file bytes, **When** viewed, **Then** the record remains
   searchable and the viewer explains the missing file.

### User Story 5 - Browse other exported records (Priority: P3)

An owner can inspect library, Codex, shared conversation, feedback, group chat
and site records supported by the export, with links back to their source.

**Why this priority**: These records extend the archive beyond chat transcripts.

**Independent Test**: Import synthetic auxiliary corpora and unknown members,
then inspect their inventory and supported read views.

**Acceptance Scenarios**

1. **Given** supported auxiliary records, **When** imported, **Then** their
   identities and available relationships are searchable or browsable.
2. **Given** unknown files, SQL or bundles, **When** imported, **Then** their
   bytes and provenance remain available without executing them.
3. **Given** account information, **When** imported, **Then** it is kept outside
   ordinary transcript search and browsing.

### Edge Cases

- Empty conversation placeholders, duplicate JSON keys, missing parents, cycles
  and repeated IDs must receive explicit findings.
- ZIP traversal, symlinks, duplicate member paths and conflicting file contents
  must not escape storage or overwrite existing data. Preserve regular member
  bytes under generated storage identities, including unsafe names in the
  inventory as untrusted metadata. Quarantine unsafe members and never follow
  symlinks or serve quarantined content.
- Exports may omit file bytes or contain references to remote resources.
- Two exports may disagree or contain different branches of the same conversation.
- Large exports must stream file bytes and expose progress and interruption state.

## Requirements

### Functional Requirements

- **FR-001**: Preserve complete source conversation records, mapping nodes and
  all unknown fields with export and revision provenance.
- **FR-002**: Preserve auxiliary members and manifests with paths, hashes and
  sizes, including unsupported formats, without executing their contents.
- **FR-003**: Keep media on the filesystem and retain source names, IDs,
  associations, MIME evidence and availability.
- **FR-004**: Detect duplicate keys, ambiguous IDs, unsafe paths and conflicting
  revisions and report them without silent replacement.
- **FR-005**: Provide a read-only reconciliation report comparing source and
  stored records, fields, graph links and file evidence.
- **FR-006**: Apply backfills to existing stored fields only through a reviewed
  plan with a backup, durable receipt and idempotent resume or rollback.
  Ordinary imports may create new conversations and append new message IDs
  under the incremental import rules. A newer source revision may update the
  conversation projection, including its selected node, after preserving the
  prior revision. Existing message fields and historical rows require reviewed
  reconciliation to change. Conflicting source records remain preserved.
- **FR-007**: Preserve historical rows and conflicting revisions during
  reconciliation.
- **FR-008**: Project the selected path from parent links, with deterministic
  fallback and diagnostics for invalid graphs.
- **FR-009**: Expose ordered typed content, citations and attachment state through
  aligned API and web contracts. Preserve source order, provide explicit
  availability and use safe, inspectable fallbacks for unknown types.
- **FR-010**: Provide a separate read view for retained branches, including
  message bodies, attachments and parent relationships from the requested
  revision. Structural nodes have no message body.
- **FR-011**: Index supported auxiliary records with provenance. Ordinary views
  accept only explicitly supported corpora and fields. Deny account records,
  unclassified corpora and raw member access through ordinary search and
  browsing.
- **FR-012**: Report import progress, counts, unsupported members and failures
  without arbitrary image byte caps. Persist import checkpoints and report
  interrupted runs. Resume against the same source identity without duplicating
  committed records or files.
- **FR-013**: Keep CLI, API and web behaviour aligned through shared core logic.

### Key Entities

- **Export**: Source identity, manifest, member inventory and import receipt.
- **Source revision**: Conversation identity, complete source record and hash.
- **Node**: Source identity, parent link, message content and metadata.
- **Transcript projection**: Selected path, ordered typed messages and fallback.
- **Asset**: Source ID, original name, hash, storage location and associations.
- **Auxiliary record**: Corpus, source identity, preserved data and links.
- **Reconciliation plan**: Field findings, proposed changes, backup and receipt.

## Success Criteria

### Measurable Outcomes

- **SC-001**: Every supported source record and member in a synthetic export
  can be recovered with matching content or byte hash after import.
- **SC-002**: A repeated import and reconciliation produce no duplicate records
  or files and no unreviewed changes.
- **SC-003**: Every source node and field is accounted for as preserved,
  conflicting or explicitly reported in the reconciliation output.
- **SC-004**: The normal transcript matches the selected path in all graph
  fixtures, including edits, cycles and missing current nodes.
- **SC-005**: Supported attachments and citations render in source order in
  browser fixtures, with explicit unavailable states for missing data.
- **SC-006**: Supported auxiliary records are discoverable by corpus and source
  identity, and private account fields are absent from ordinary search.

## Assumptions

- The downloaded export is the evidence for its own revision. Existing local
  history may contain other revisions.
- Live changes require review of the specific reconciliation plan.
- The prior tree fidelity draft provides context. Its destructive rebuild
  assumptions do not apply to the existing archive.
- Unknown records can be preserved before a dedicated viewer exists.

## Implementation Guardrails

- Use synthetic fixtures and test-first delivery. Keep private exports local.
- Keep parsing and reconciliation in `chatgpt_archive/`, HTTP shaping in
  `api/` and presentation in `web/`.
- Preserve the original export and existing user data. Store media on disk.
- Do not execute SQL, bundles or embedded scripts from exports.
- Live backfill and external fetching are outside automatic import.
