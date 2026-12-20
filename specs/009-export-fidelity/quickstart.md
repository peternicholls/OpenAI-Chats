# Validation guide

## Prepare

Use a disposable SQLite database and media directory. Generate synthetic
exports with two revisions, branches, structural nodes, citations, unknown
parts, missing assets and auxiliary files. Keep real downloads outside the
repository.

## Preserve and compare

Interrupt a synthetic import after a checkpoint, then resume with the same source.
Verify staged files and reject a changed source.

Import the first export and compare source member hashes and record counts.
Repeat the import and confirm no duplicate revision or file appears. Import the
second revision and confirm both remain available. Run the read-only inventory
against an older synthetic database and inspect the proposed changes.

## Reconcile

Back up the disposable database. Apply a reviewed plan, interrupt a run and
resume it. Confirm conflicts and local favourites remain unchanged. Restore
from the backup and verify the receipt identifies all applied changes.

## Read

Run the API against the disposable database. Check the selected path, branch
inspection, typed parts, citations, original filenames and missing states.
Run TypeScript checks before building the web surface. Exercise the built-in VS Code browser
and relevant Compose configuration against the disposable data.

## Review

Compare the resulting counts with the source inventory. Record failures and
unresolved evidence. A live backfill requires its own reviewed plan and backup.


## Operator commands

The [export fidelity guide](../../docs/EXPORT_FIDELITY.md) documents CLI import,
member retrieval, resume and reviewed reconciliation. The
[live reconciliation proposal](live-reconciliation-proposal.md) records the
separate owner review and disposable rehearsal for any live work.
