# Recover images in an existing archive

## Why an image can remain unavailable

The CLI import command and the web upload both call `refresh_archive`. It merges
messages by conversation and message ID. Existing messages are not rewritten;
older rows may contain the string representation of an asset pointer and no
`source_payload` column or value. The importer discovers images from the
incoming source payload and copies referenced files after the database commit.
Updating the importer alone does not populate the cache for an old database.
The import result now reports image outcomes separately from the message delta.

The importer accepts ZIPs and extracted directories. Its automatic image pass
looks only at the export root and one directory below and skips duplicate IDs
and unsupported signatures. Image files are copied in chunks without a byte cap.
Existing targets are skipped. Discovery errors leave the committed messages
intact and are logged and reported as `discovery_failed`. The web endpoint
streams ZIP uploads to a temporary file and deletes it after processing.
The CLI also accepts extracted folders.

The API resolves `file-service://` pointers at the archive root, then the
database cache. For `sediment://` it first checks the conversation's
`image` and `audio` directories, then the root and cache. An exact
`file_ID.dat` or a unique `file_ID-…` file is accepted; multiple matches do
not resolve. The archive root comes from `CHATGPT_ARCHIVE_DIR`, the API's
`archive_media_dir` setting, or the database's sibling `media` directory.
The database cache is `<database filename>.media` beside the database.
The API detects raster MIME types from the signature of `.dat` files.
The transcript renders the attachment token in place and shows an unavailable
notice when the pointer cannot be resolved.

## Review and recover

Use the same database path the running API uses. Keep the export and the
inventory private. The inventory includes IDs, source paths and hashes. The
commands below assume the package is installed and use a local ZIP or an
extracted directory:

```sh
chatgpt-archive --db /path/to/chats.db recover-media /path/to/export.zip > /private/path/inventory.json
```

If the API has a custom `archive_media_dir` setting, pass
`--archive-dir /path/to/media` on both commands. `CHATGPT_ARCHIVE_DIR`
takes precedence, as it does in the API. Recovery uses no-follow filesystem
operations on macOS and Linux.

This is read only. Review `counts`, `bytes`, `unsafe_entries` and each
asset's reason. Matching requires the same conversation ID, message node ID
and asset ID in the export. The report counts references, so bytes can repeat
when several messages refer to one asset. `available` means a unique,
signature checked raster was found. Other outcomes are
`already_present`, `missing`, `ambiguous`, `unsupported`,
`conflicting` and `skipped` (including unsafe IDs and read failures).
Unsafe archive entries are listed separately. Missing or ambiguous files are
never copied. The conversation JSON is read into memory; allow sufficient
RAM for large exports.

After a separate decision to write, apply using that reviewed
inventory:

```sh
chatgpt-archive --db /path/to/chats.db recover-media /path/to/export.zip --apply --inventory /private/path/inventory.json
```

The command rebuilds the inventory and refuses a changed result. It writes
only new verified files to `<database filename>.media`, without changing
message or conversation records. Files use `<asset ID>-imported.dat`.
A run produces a `recovery-<id>.jsonl` receipt in that directory containing
created filenames, sizes and SHA-256 hashes. Existing files are never
overwritten. The output reports the receipt and remaining candidates. Use
`--limit` if you want to copy only a bounded batch.

To resume, generate and review a fresh inventory, then repeat the command
with the new inventory. Already present files are skipped. A crash between
file creation and receipt flush can leave an unrecorded file; compare a fresh
inventory against the previous one before handling it.

For rollback, stop recovery and the API, inspect the receipt, and remove only
files listed in that receipt whose current SHA-256 still matches. Do not
remove files with changed hashes or files listed only as already present.
Keep the receipt until rollback is complete. No database rollback is needed.

To select a particular available asset, add `--asset <asset ID>` to the
apply command. Repeat the option for multiple IDs. The full reviewed inventory
is still checked before copying.

For Docker, run recovery on the host against the database mounted at `/data`.
The resulting `chats.db.media` directory is visible inside the container.
Before recreating containers, check the existing mounts and set
`CHATGPT_ARCHIVE_HOST_DIR` to the intended host media directory. Compose
mounts this directory at `/data/media` and otherwise defaults to `./archive`.
An incorrect mount can hide previously available media.

## Verification

The recovery tests cover old rows without a source payload, both pointer
schemes, ZIP and directory exports, duplicate and unsafe entries, conflicts,
size limits, batch resumption and API MIME resolution. A disposable browser
session also loaded the locally held reference WebP between its surrounding
text and displayed the unavailable notice for a missing pointer. The private
asset was not added to the repository. No live recovery was performed.
