---
description: "Dependency-ordered implementation tasks for incremental ChatGPT archive import"
---

# Tasks: Incremental ChatGPT Archive Import

**Input**: [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [API contract](contracts/incremental-import.openapi.yaml), and [verification guide](quickstart.md).
**Tests**: Use synthetic exports and disposable SQLite databases. For new regression cases, verify they fail for the expected reason before implementing the behavior.

## Phase 1: Setup

- [x] T001 Run the existing smoke cases in `tests/test_importer.py`, `tests/test_cli.py`, and `tests/integration/test_api_import.py` to establish the baseline for first import, repeat import, and web ZIP upload. Record any pre-existing failures without changing unrelated code.

## Phase 2: Foundational

- [x] T002 Define the shared typed refresh result and input-error categories in `chatgpt_archive/importer.py` using the counters in `specs/007-incremental-archive-import/data-model.md`. Keep the committed result distinct from provisional progress and retain the public library import signature and tuple shape.

## Phase 3: User Story 1 - Add New Chats and Messages (P1, MVP)

**Goal**: Import a local ZIP or folder into an existing archive, adding only unseen history and safe metadata updates, without affecting local organization.

**Independent test**: Seed a tagged favorite and saved history missing from the new export. Import a fresh export with a same-title but distinct chat and a follow-up in the favorite. Verify the new messages are keyword-searchable immediately, the favorite keeps its ID, tags and favorite status, and omitted history remains intact.

### Tests

- [x] T003 [P] [US1] Add a synthetic overlap regression in `tests/test_importer.py` for distinct same-title chats, stable IDs, newer metadata, new messages, omitted history, preserved local tags/favorites, and immediate keyword visibility through `chatgpt_archive/search.py`.
- [x] T004 [P] [US1] Add focused CLI coverage in `tests/test_cli.py` for equivalent ZIP/folder input, including a wrapped export and a fixture containing ancillary files; verify source bytes remain unchanged and the selected temporary database receives the refresh.

### Implementation

- [x] T005 [US1] Implement shared read-only source loading and validation in `chatgpt_archive/importer.py`. Read exactly one supported root or one-level wrapped `conversations.json` from a ZIP or directory. Reject unreadable containers and unreadable, missing, corrupt, unsupported, or ambiguous conversation payloads; do not read or validate ignored member contents. Normalize consumed fields and identifiers before writing, coalesce equivalent duplicates, and reject conflicting duplicates.
- [x] T006 [US1] Implement the additive merge and collect its committed result in `chatgpt_archive/importer.py`. Acquire the SQLite write transaction before checking stored IDs; load existing message IDs per matched conversation, insert unseen records, update supplied metadata only for strictly newer known timestamps, and leave stored messages, local associations, and omitted records untouched. Roll back on failure, including existing FTS trigger writes. Route the legacy tuple API through this merge without enabling optional embeddings from the refresh path.
- [x] T007 [US1] Wire ZIP and folder input to the shared refresh in `chatgpt_archive/cli.py`, retaining the existing database selection and legacy JSON fields and keeping the operation local without a rebuild. Verify the core and CLI tests in `tests/test_importer.py` and `tests/test_cli.py`.
- [x] T008 [US1] Route `api/services/archive_service.py` web ZIP ingestion through the shared refresh instead of extracting the entire ZIP, preserving the existing upload limit in `api/routers/import_.py`, cleanup of only the upload temporary file, and the existing processing/terminal flow. Verify new records and messages through browse and keyword search in `tests/integration/test_api_import.py`; terminal delta assertions belong to US2.

**Checkpoint**: The CLI and existing web upload can refresh stored history, independently of the new user-facing delta presentation.

## Phase 4: User Story 2 - Verify and Safely Repeat an Import (P2)

**Goal**: Show what actually committed, identify no-op retries, and report failures without partial changes or stale results.

**Independent test**: Import a valid overlap export, check added/updated/unchanged and message counts, and rerun it to verify the no-op. Then try invalid input and force a write failure after an insert; verify the failure reason and unchanged browse/search results.

### Tests

- [x] T009 [P] [US2] In `tests/test_importer.py`, cover repeat imports, a valid empty export, stale/equal/unknown update times, absent metadata, identical and conflicting input duplicates, invalid records after valid ones, and a forced write failure after an insert. Test unreadable ZIPs and corrupted conversation members as failures, and corruption confined to an ignored member as a successful import. Verify failed merges leave stored records and FTS results unchanged.
- [x] T010 [P] [US2] In `tests/test_cli.py`, assert exact committed delta counters and explicit no-op output while preserving legacy JSON count meanings. For rejected input and failed writes, assert a nonzero exit, a useful error on stderr, and no success payload on stdout.
- [x] T011 [P] [US2] Cover upload errors, pending state without stale deltas, and overlapping uploads in `api/tests/test_import.py`; cover matching terminal polling/SSE success and error payloads in `api/tests/test_progress.py` and `tests/integration/test_api_import.py`. Test startup recovery of a legacy completion as idle without a delta and a current completion with its real delta. Verify embedding progress is unchanged.
- [x] T012 [P] [US2] In `web/__tests__/components/ImportProgress.test.tsx`, cover failure. In `web/__tests__/components/ImportDialog.test.tsx`, cover two accepted uploads whose first polls are already complete, demonstrating committed counts, a no-op, and cache invalidation only for the changed import. Cover a stale earlier response in `web/__tests__/hooks/useImportProgress.test.ts`.

### Implementation

- [x] T013 [P] [US2] In `chatgpt_archive/cli.py`, report all committed counts and explicit no-op status in human output and the additive JSON `delta`; keep legacy processed/inserted counts distinct. Report validation and write failures using the existing exit and error-output conventions.
- [x] T014 [P] [US2] Define the typed import-specific progress/delta response in `api/models/responses.py` and the matching web type in `web/src/types/index.ts`; follow `specs/007-incremental-archive-import/contracts/incremental-import.openapi.yaml` without changing embedding progress.
- [x] T015 [US2] In `api/routers/import_.py`, `api/routers/progress.py`, and `api/services/archive_service.py`, claim pending before acknowledging an upload, reject a second active upload with `409`, and verify both polling and SSE publish the same committed-only delta. Normalize restored legacy completions without delta to idle with zero progress; preserve real completion deltas. Clear prior per-run data at acceptance and publish a failure reason with no delta on error, including rollback and upload cleanup.
- [x] T016 [US2] Render committed counts, no-op status, and failures in `web/src/components/import/ImportProgress.tsx` and `web/src/components/import/ImportDialog.tsx`. Reset prior progress and terminal handling when an upload is accepted; in `web/src/hooks/useSSE.ts`, discard responses from older polling cycles and handle an immediate terminal result without requiring an intermediate status. Invalidate browse, detail, and search queries via `web/src/hooks/queryKeys.ts` exactly once per changed completion, never on failure or no-op.

**Checkpoint**: The owner can distinguish a committed refresh, a no-op, and a failure across CLI and web.

## Phase 5: Polish and Cross-Cutting Verification

- [x] T017 Update `docs/USAGE.md`, `docs/API.md`, and `docs/REST-API.md` with supported ZIP/folder input, how older and repeated exports merge, legacy vs. delta counts, failures, and the CLI path for archives exceeding the web upload limit.
- [x] T018 Follow `specs/007-incremental-archive-import/quickstart.md` using synthetic data. Run the focused pytest and Vitest selectors above and the existing `web/package.json` lint/build checks for changed web surfaces. Verify browse and keyword visibility and stable saved chat exports. Run the documented 64,000-message keyword benchmark and require p95 below 500 ms for each query. Do not use the owner's archive or database.

**Verification:** 108 Python tests and 20 web tests passed; focused web lint, TypeScript, and the production build passed. On arm64 macOS 27.3 with SQLite 3.55.0, keyword-search p95 was 0.040 ms (rare), 0.337 ms (common), and 0.024 ms (no match). Python verification used an isolated Python 3.12 environment with FastAPI 0.115.14 because the project virtual environment had a stale interpreter link and the latest FastAPI rejected the pre-existing `Query(enum=...)` usage.

## Dependencies and Execution Order

| Tasks | Prerequisites |
|---|---|
| T002 | T001 |
| T003, T004 | T002 |
| T005 | T003, T004 |
| T006 | T005 |
| T007 | T006 |
| T008 | T007 |
| T009-T012 | T008 |
| T013 | T009, T010 |
| T014 | T011, T012 |
| T015 | T009, T011, T014 |
| T016 | T012, T015 |
| T017 | T013, T016 |
| T018 | T017 |

### Parallel Examples

- **US1**: T003 and T004 can run together; they use separate test modules and the shared design contract.
- **US2**: T009 through T012 can run together; they touch disjoint test files. Once their prerequisites are met, T013 and T014 can run together; they touch separate runtime surfaces.

## Implementation Strategy

Deliver US1 first and verify the ZIP/folder merge against the disposable fixture. US2 builds on the same committed result and has its own verification scenario; do not add a second import path. Finish by checking compatibility and documentation across the CLI, API, and web.
