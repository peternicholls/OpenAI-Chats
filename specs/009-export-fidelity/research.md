# Research and decisions

## Source and revision identity

Use the export manifest where available and hash original member bytes. Hash
canonical record JSON separately for revision comparison, recording the
canonicalisation version. Identical content can share storage while each export
retains its membership and original path. Preserve conflicting revisions.
A duplicate JSON key is ambiguous evidence and must be reported before normal
JSON decoding can discard it.

## Existing database

The audit found missing payloads for all 111,094 matching messages and different
metadata for all 88,583 nonempty source metadata records. The current merge
skips existing message IDs. Use a read-only plan with field findings and source
hashes, then apply only reviewed changes against matching database preconditions.
Use SQLite's backup API for a consistent backup, including WAL state. Keep
historical rows and local favourites and tags. Reject stale plans and conflicting
records. Persist receipts and checkpoints so interrupted work can resume.

## Graph projection

Use `current_node` and parent links to select the normal path. Preserve the
entire mapping, including structural nodes and unknown fields. When the path
cannot be resolved, use a stable timestamp order with node ID as a tie breaker,
report the reason and avoid infinite traversal. Keep alternate paths available
through an explicit read view. The earlier clean rebuild assumption does not cover the live archive.

## Content and media

The API currently renders flattened text and selected metadata. Read preserved
content through typed projections and retain unknown parts for inspection.
Resolve citations only from validated links. Keep bytes on disk and associate
source names, hashes and pointer IDs using the existing media services.
Use streaming copies with path validation and no overwrite on conflicts.

## Auxiliary records

Inventory every member. Preserve unknown bytes without executing SQL, bundles
or scripts. Index known library, Codex, shared chat, feedback, group chat and
site records by corpus and source ID. Account records remain outside general
search and browsing. Remote links are evidence until a user chooses to open
them. Do not fetch them during import.

## Alternatives rejected

Recreating the live database would discard local state and historical nodes.
Adding fields only to the UI would leave source data missing. Storing file blobs
in SQLite conflicts with the constitution. A separate importer for each surface
would allow the CLI and web to diverge.

## Import and recovery boundaries

Preserve each source revision before updating a projection. Ordinary imports
may append new message IDs and update newer conversation projections under the
existing incremental import rules. Existing message fields and historical rows
change only through a reviewed backfill. Retain conflicting revisions.

Checkpoint each completed unit with the source hash and durable receipt. Stage
files before publishing them and reconcile staged files on resume. Reject a
changed source and verify committed units before continuing.

## Quarantine and access

Store unsafe regular members by generated identity in quarantine, keeping
the original name as untrusted metadata. Do not follow symlinks or serve
quarantined bytes. Retain duplicate entries separately. Ordinary read views
allow only supported corpora and reviewed fields. Deny account and raw member
access through those views.
