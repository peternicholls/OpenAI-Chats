# Commission — Recover attachments in existing imports

**Status:** Open for implementation  
**Branch:** `004-frontend-formatting`  
**Tracking:** [GitHub issue 8](https://github.com/peternicholls/OpenAI-Chats/issues/8)

## Objective

Recover locally available image assets for conversations already in the archive. The conversation API should resolve a matching exported image and the browser should display it in its original message position.

## Verified example

* [CD Abstraction Layers](http://localhost/conversation/6b256dbe-feac-83eb-9806-4298904457ac), user node `21883bf3-a38a-4b4a-a6a5-936ca958187d`, points to `file_0000000003048243908089b95f2f5cb3`.
* The December export contains one matching `.dat` file, 52,842 bytes, with a WebP signature. The pointer uses the `sediment://` scheme.
* The live database retains the pointer and has no source payload for this node. The configured media directory and database media cache contain no matching file. The API resolves the pointer as unavailable.
* The current importer copies referenced images during import. The existing archive has no database media cache. The original ZIP is 1.3 GB and exceeds the web importer’s 500 MB limit.
* The target file falls below the current per-file and aggregate import limits. No successful recovery of this asset was observed.

## Work requested

1. Trace the current CLI and API import paths, the database-specific media cache and root and conversation media resolution. Explain how a previously imported pointer can remain unresolved after the code change. Identify silent skips and reported errors.
2. Add a read-only recovery inventory for an existing database and a ZIP or extracted export. Match conversation, message and exact asset IDs. Report available, already present, missing, ambiguous, unsupported, conflicting and skipped assets, with reasons and byte totals.
3. Implement an explicitly invoked media recovery operation. Copy only verified, referenced local raster assets into the intended media store. Validate file signatures, prevent path traversal and symlink escapes, and reject ambiguous matches. Preserve existing files and message records.
4. Make size limits and incomplete recovery visible. Provide a controlled way to resume or select a bounded batch. Document where files are written and how to identify and roll back files created by a recovery run.
5. Verify the result using a disposable database and media directory. Check API resolution and browser display with synthetic fixtures and a locally held copy of the reference asset. Include repeated recovery and failure cases.
6. Document the operator workflow for large exports through the CLI. Explain the web upload limit and how to review the dry run before a live recovery.

## Acceptance

* A previously imported image pointer resolves after media recovery without changing message text, IDs, ordering or conversation metadata.
* Exact-ID `.dat` WebP files work in both root and conversation lookup paths where applicable. The API returns the correct MIME type and the browser displays the image.
* Repeating recovery creates no duplicate files and does not overwrite conflicting content.
* Missing, ambiguous, oversized and unsafe assets receive explicit report entries. Recovery can be resumed after interruption.
* ZIP and directory fixtures cover the old database format with no `source_payload`, both pointer schemes, duplicate IDs and unsafe paths.
* Browser review confirms the image appears in the original position and the unavailable notice remains for genuinely missing assets. Preserve existing transcript formatting, sidebar and footer.

## Boundaries

Develop and verify against disposable databases and media stores. Keep original exports unchanged. Live recovery requires a reviewed inventory and a separate decision. Do not backfill message metadata as part of this operation. Use synthetic fixtures in the repository and keep private export content local.
