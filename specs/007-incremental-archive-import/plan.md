# Implementation Plan: Incremental ChatGPT Archive Import

**Branch**: `007-incremental-archive-import` | **Date**: 2026-12-18 | **Spec**: [spec.md](spec.md)
**Input**: [Feature specification](spec.md)

## Summary

Make the existing import command accept a fresh ChatGPT ZIP or extracted export and apply its delta to the selected archive. Share one local refresh engine between the CLI and the existing ZIP import API. Validate and deduplicate the export before writing; merge by original identifiers within one SQLite transaction; report committed changes separately from processing progress. Preserve existing browsing, keyword search, tags, favorites, and historical messages.

## Technical Context

**Language/Version**: Python 3.10+ for the library and CLI, Python 3.11+ for the API, existing TypeScript/React for the web import view.  
**Primary Dependencies**: Click, Python standard-library JSON and ZIP support, FastAPI, Pydantic, Next.js 16, React 19, TanStack Query. No new dependencies.  
**Storage**: Existing SQLite database, including FTS5, foreign keys, and current migrations.  
**Testing**: pytest, FastAPI integration tests, focused Vitest coverage for the import view.  
**Target Platform**: Local macOS development and the existing local CLI/web deployment.  
**Project Type**: Python library/CLI with a web application.  
**Performance Goals**: One pass to validate and deduplicate input, no per-message database lookup for existing IDs, no full index rebuild, and keyword search below 500 ms at p95 for each query in the [synthetic benchmark](quickstart.md#keyword-search-benchmark).  
**Constraints**: Local-only refresh, existing web ZIP upload limit, no automated account access, no attachment binary import, no semantic indexing in the refresh path.  
**Scale/Scope**: A full export with many overlapping conversations; use the CLI for archives that exceed the web upload limit.

## Constitution Check

| Gate | Before research | After design |
|---|---|---|
| Data-first and idempotent | Pass | The supplied export is read-only; original IDs govern an additive merge and repeat imports are no-ops. |
| CLI-first | Pass | Implement ZIP/folder support, human and JSON summaries, and nonzero failure exits in the existing command before adapting the web interface. |
| Fast search | Pass | Existing message FTS triggers index new messages inside the import transaction; keyword results read current conversation metadata. |
| Format-agnostic export | Pass | No changes to export formats or existing message structure. |
| Simplicity and integrity | Pass | Reuse current storage and interfaces. Validate before merge; serialize writers and roll back failures. No destructive operation or new migration is required. |

## Project Structure

### Documentation (this feature)

```text
specs/007-incremental-archive-import/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── incremental-import.openapi.yaml
```

### Source Code (repository root)

```text
chatgpt_archive/
├── importer.py                  # Shared archive reader, validation, and merge
└── cli.py                       # ZIP/folder input and committed summary
api/
├── models/responses.py          # Optional import-only delta on progress
├── routers/import_.py           # Existing upload flow and pending state
├── routers/progress.py          # Existing polling and SSE representation
└── services/archive_service.py  # Background refresh and terminal result
web/src/
├── components/import/           # Summary rendering and cache invalidation
├── hooks/useSSE.ts               # Polling lifecycle for each accepted import
└── types/index.ts               # Import delta payload type
tests/
├── test_importer.py             # Merge, validation, rollback, and FTS coverage
├── test_cli.py                  # Input parity, JSON compatibility, and errors
└── integration/test_api_import.py
web/__tests__/                   # Import completion, no-op, and error behavior
```

**Structure Decision**: Extend the existing importer and import surfaces. Do not add another importer service, database schema, upload endpoint, or frontend route.

## Implementation Sequence

1. **Core refresh**: Introduce a typed result and a shared ZIP/folder reader. Normalize the supported conversation structure, validate it before writing, and classify duplicate records. Merge with stable row IDs and an explicit write transaction. Verify rollback includes full-text index entries and the result is returned only after commit.
2. **CLI and compatibility**: Route the current import command through the refresh result. Keep existing JSON count meanings and add the delta alongside them. Keep the existing library return shape via a thin wrapper over the shared merge; do not invoke optional embeddings from CLI or web refresh. Update the CLI, library, and REST documentation for affected contracts.
3. **API and web**: Reuse upload, polling, and SSE. Set pending before clients poll, publish the delta only on completion, and keep upload cleanup and limits. Restore legacy completed snapshots without a delta as idle, without synthesizing counts. Decline overlapping web uploads rather than letting one replace another's progress. Reset the UI and polling lifecycle on each accepted upload, including when the first poll is already terminal. Show summaries and no-op results, and invalidate existing browse, detail, and search queries when the import changes data.
4. **Verification**: Run targeted importer, CLI, API, and web tests, including the [quickstart scenarios](quickstart.md). Use synthetic fixtures and temporary databases; do not test on the owner’s archive. Confirm the old CLI JSON keys and embedding progress remain compatible.

## Complexity Tracking

No constitution exceptions.
