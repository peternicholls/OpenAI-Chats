# Export fidelity validation

## Preparation

| Checklist | Total | Complete | Open |
| --- | ---: | ---: | ---: |
| Requirements | 8 | 8 | 0 |

The implementation extends 007 incremental import and keeps 005 date ordering
and 004 transcript segments in their existing layers. It uses a disposable
database for imports and reviews. The pre-existing worktree included media
recovery and archive views. The new routes reuse the core evidence inventory.
The mounted file browser now limits listing and downloads to identified
attachments.

## Source verification

| Measure | December export |
| --- | ---: |
| Input conversation records | 2,991 |
| Empty placeholders | 1 |
| Preserved conversation revisions | 2,990 |
| Projected message rows | 111,094 |
| Original members independently matched by size and SHA-256 | 3,017 |
| Indexed auxiliary records | 1,931 |

The complete import used about 501 MiB peak RSS. Files were streamed and
conversation records were staged on disk before the projection transaction.
The repeat import added no conversations, messages, revisions or auxiliary
records. Private source bytes and the disposable database stayed local.

Synthetic cases verified split imports, duplicate records and JSON keys,
unsafe names, symbolic links, conflicting bytes, missing attachments and MIME
evidence. An interrupted import resumed against the original source identity,
and a changed source was rejected. The operator copy command verified a
preserved member before making the copy.

## Reviewed reconciliation

The read-only inventory left the disposable database unchanged. A simulated
interruption rolled the writes back, a verified backup restored into another
disposable database and the same reviewed plan then completed successfully.
The tests verified stale-plan rejection and preserved historical messages,
favorites and tags. A scoped plan can attach a matching retained graph where
the source and stored path evidence agree.

## Viewer and runtime

The TypeScript check passed. The Python suites passed 488 tests and Vitest
passed 229 tests on Node 20, matching the production image.
The isolated Docker Compose API, web and nginx services used a disposable
database and read-only synthetic source mount. In the integrated VS Code
browser, the synthetic transcript showed its selected answer, the alternate
branch body, the named image, the missing audio notice and the citation link.
A cycle fixture displayed the time-ordered fallback and its diagnostic. The
archive records page showed the library record and its source member provenance.
After rebuilding, the Compose API verified the newer selected path and the
older revision’s attachment states. The desktop locked before that second
browser pass. The component suite verified selecting and reading the older
revision.

The storage, reconciliation, API and web changes satisfy the corresponding
constitution checks. The final deployment decision and any live reconciliation
remain outside this implementation. The
[live reconciliation proposal](live-reconciliation-proposal.md) describes
the separate review and rehearsal.
