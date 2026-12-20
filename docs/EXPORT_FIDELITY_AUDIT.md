# Export fidelity audit

## Scope

Compared the December downloaded ZIP with the live SQLite archive using read-only
connections. The audit covered all 30 conversation files, every message node,
the selected path through each conversation, stored fields and the other ZIP
members. It also inspected the current importer, API and viewer. No database
records or export files were changed during this audit.

The aggregate comparison can be repeated with

```sh
python3 scripts/audit_export_fidelity.py /path/to/chats.db /path/to/export.zip
```

The script prints counts and field names. Keep the output private alongside the
export. It reads each conversation JSON file into memory.

## Conversation and message fidelity

| Finding | December export and live database |
| --- | --- |
| Conversations | All 2,990 exported conversations match by ID. |
| Message nodes | All 111,094 exported message nodes match by ID. The export also has 2,990 structural nodes. |
| Structured content | All 111,094 matching live messages lack `source_payload`. The database stores flattened parts where available. |
| Reasoning records | The export contains 45,062 thoughts records and 9,803 reasoning recaps. Their structured bodies have no corresponding stored message text. |
| Metadata | Of 88,583 messages with nonempty source metadata, 66,477 have empty stored metadata and 22,106 have different metadata. None match in full. |
| Selected path | All 2,990 source current-node values differ from the stored value. The export has 106,544 message nodes on the selected path and 4,550 off it. |
| Historical nodes | The database has 26,151 nodes absent from this export. Of these, 18,957 pass the database visibility filter and 7,194 do not. |
| Parent links | 12,787 matching nodes have a different stored parent. Roles and content types match for all matching messages. |
| Flattened parts | 543 multimodal messages differ from the current importer's flattened representation. This comparison alone does not establish which version is correct. |

The viewer reads messages in database insertion order, filters hidden rows and
groups processing turns. It does not traverse the exported current-node path.
Consequently, old branches can appear alongside the selected branch. Some
historical nodes may be valuable and should be retained as history.

## Additional information in the download

- Message metadata contains 44,310 content references across 6,110 messages,
  83,194 search-result groups, 2,864 attachment entries and 840 image results.
  The viewer can resolve some citations and render some structures from stored
  metadata or text. Missing or changed metadata limits that behaviour.
- Content includes multimodal parts, audio transcriptions, audio and video
  pointers, dimensions and other part metadata. Flattening dictionaries into
  text loses their types and relationships.
- Conversation records include memory scope, study mode, memory preferences,
  template IDs, starring, plugins and voice settings. The conversation table
  stores only a small subset. Local favourites have their own meaning.
- `library_files.json` has 1,796 records, including file names, MIME types,
  provenance, state and origin links. Its categories include 507 images, 637
  text files, 208 PDFs, 443 other files and one video. Exactly 1,605 records
  have a matching `file_id.dat` member. The separate
  `conversation_asset_file_names.json` maps 1,891 present asset filenames to
  original names. The recovery cache uses generated names and does not retain
  that mapping.
- `codex.json` contains 27 records and 108 turns. The importer does not read it.
  Shared conversations, group chats, message feedback, conversation summaries
  and user settings are separate files. Account data in `user.json` is also
  outside the conversation importer and needs careful handling.
- The archive includes 91 JSON files under `sites/`, nine bundles, six binary
  files and five SQL files. These cover site projects, deployments, repositories,
  versions, workspaces, workers and related state. The importer ignores them.
  The ZIP also includes manifests, notices and a static index.

## Why reimporting does not close the gap

The current importer reads only conversation JSON files and selected media.
For new messages it stores the content object and message metadata, plus a
source order value. It retains the current node for new conversations and
updates it when a newer conversation revision is accepted.

The merge skips existing message IDs. It does not fill missing payloads or
metadata for those rows. It also leaves conversation fields outside its model
unrecorded. The API currently reads flattened text and metadata without reading
the structured payload. The existing reconciliation helper can fill some
missing fields under strict conditions, but it does not preserve the full
export or resolve conflicting versions.

## Recommended work

1. Preserve the complete source records and graph, with export provenance and
   revision identity. Retain original auxiliary files and their manifests
   locally. Keep account information separate from ordinary browsing.
2. Produce a read-only reconciliation report for existing rows. Compare source
   revisions, metadata, parent links and selected paths. Preserve conflicting
   historical records and review proposed changes before writing.
3. Add typed rendering for multimodal parts, citations, attachments and
   available summaries. Use the selected path for the normal transcript and
   provide a separate way to inspect retained branches.
4. Index library files and asset name mappings. Handle other export corpora
   separately, with explicit support for each format. Preserve unknown records
   without executing bundles or SQL.
5. Verify a disposable import against the source and test the API and viewer
   with representative synthetic fixtures before any live backfill.

The counts describe this particular export and database snapshot. The audit
cannot recover data absent from the downloaded archive or establish why two
different historical values diverged.
