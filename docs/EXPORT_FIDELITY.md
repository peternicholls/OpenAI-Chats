# Export fidelity

Import a ZIP or extracted export into a local archive. The importer preserves
readable member bytes and complete conversation revisions, then applies the
incremental update rules. Conversation records and provenance live in SQLite.
Member bytes live in the database’s sibling `<database-name>.sources` directory.
Keep that directory with the database and protect both as private archive data.

```sh
chatgpt-archive --db /path/to/chats.db --json import /path/to/export.zip
chatgpt-archive --db /path/to/chats.db source list
chatgpt-archive --db /path/to/chats.db source members EXPORT_ID
chatgpt-archive --db /path/to/chats.db source copy-member EXPORT_ID ORDINAL /path/to/new-file
```

The import receipt reports matching and new revisions, conflicts, quarantined
members, unsupported members, and indexed auxiliary records. The member inventory
records original names, byte counts, SHA-256 hashes, and storage status. Unsupported
regular files are preserved for local retrieval. Unsafe or duplicate paths are
never used as storage paths. A conflicting JSON key prevents the ambiguous
record from becoming a transcript, while independent records in the same
member can still import. Links and special files are recorded as evidence.
Unreadable members have no verified bytes to copy.

If an import stops after the source is identified, the source catalog shows
`interrupted` or an unfinished `processing` checkpoint. Use the same source
for a retry. The importer verifies committed blobs, recovers interrupted
staging and retries the projection transaction. A checkpoint does not require
an API upload to remain in the temporary upload directory.

```sh
chatgpt-archive --db /path/to/chats.db import /path/to/export.zip --resume EXPORT_ID
```

The web upload route also accepts `POST /api/import?resume=EXPORT_ID` with the
same ZIP. When an import stops before the source identity is recorded, submit
it again as an ordinary import.

## Review existing rows

Keep the review plan and backup outside the export directory. Make the source
available at both stages. The inventory compares stored fields, graph links,
revisions and file evidence without applying changes. Use the optional
`--conversation` and `--node` scopes to narrow a review. A node-only repair
within one conversation is limited to eligible missing metadata.

```sh
chatgpt-archive --db /path/to/chats.db reconcile inventory /path/to/export.zip > /private/review.json
chatgpt-archive --db /path/to/chats.db reconcile apply /path/to/export.zip \
  --plan /private/review.json --backup /private/chats-before-review.db
```

Review `findings` and `proposed` before running apply. The plan binds the
selected scope, database snapshot, export identity and exact proposed changes.
Apply takes a SQLite backup, fills only eligible fields and records a receipt
in the same transaction. Conflicting values and historical rows remain intact.
A fully preserved matching revision can become the selected source path for a
legacy row after review. If an apply stops, rerun the same command with the
same backup. A changed source or database requires a fresh review. To inspect
the rollback state, restore the backup in a disposable directory with the
original database filename and a matching copy of the source store.

## View preserved data

Conversations with a selected source revision display the saved path, with a
visible diagnostic when a time-ordered fallback is needed. **Source branches**
opens a separate revision and node reader. The transcript shows attachment
availability and exposes citations under **Sources**.

**Archive records** browses library, Codex, shared conversations, feedback,
group chats, sites and conversation summaries with export provenance. Account
records and unsupported members are available through the local source
inventory. They are excluded from regular web browsing and transcript search.
