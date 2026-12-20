# Tasks: Export Fidelity

All tasks are planned. Tests use synthetic data and must fail for the intended
reason before the corresponding implementation. Parallel tasks marked [P]
touch separate files. Complete each phase gate before its dependent phase.

## Phase 1 - Preparation

- [x] T001 Review the audit, constitution and existing 005, 007 and 004 work. Record overlapping changes and baseline checks.
- [x] T002 [P] Add synthetic split exports with unknown fields, branches, attachments and auxiliary members in `tests/fixtures/export_fidelity/split/`.
- [x] T003 [P] Add synthetic old database and conflicting revision fixtures in `tests/fixtures/export_fidelity/history/`.

## Phase 2 - Preserve source records (US1, FR-001, FR-002, FR-003, FR-004, FR-012, FR-013)

- [x] T004 Write failing tests for complete record and node preservation, unknown fields, repeated revisions and permitted incremental projection updates in `tests/unit/test_source_preservation.py`.
- [x] T005 Add versioned source records, export membership and revision hashes through `chatgpt_archive/db.py` migrations and `models.py`.
- [x] T006 Extend `chatgpt_archive/importer.py` to preserve full source records and graph through the shared import path.
- [x] T007 Write failing tests for member hashes, duplicate keys, quarantined unsafe names, symlinks and conflicting members in `tests/unit/test_export_members.py`.
- [x] T008 Implement streaming member inventory and quarantine by generated identity in the core import pipeline, reusing `chatgpt_archive/media.py`.
- [x] T009 Write failing tests for progress, unsupported members and consistent CLI/API results in `tests/api/test_import.py` and `tests/test_importer.py`.
- [x] T010 Write failing tests for interrupted imports, staged files, changed sources and idempotent resume in `tests/unit/test_import_checkpoints.py`.
- [x] T011 Implement source identity checkpoints, staged file recovery and resume in the shared importer.
- [x] T012 Wire counts and findings through `chatgpt_archive/cli.py`, `api/services/archive_service.py` and the import response.
- [x] T013 Validate repeat imports and byte hashes against the synthetic fixtures.

## Phase 3 - Reconcile existing data (US2, FR-005, FR-006, FR-007)

- [x] T014 Write failing dry run tests for missing fields, parent differences, duplicate IDs and conflicting revisions in `tests/unit/test_reconciliation.py`.
- [x] T015 Extend `chatgpt_archive/reconciliation.py` to compare source revisions, graph and stored fields without writes.
- [x] T016 Write failing tests for stale plans, backups, interruption, resume and retained local settings in `tests/unit/test_reconciliation.py`.
- [x] T017 Implement reviewed plan application with SQLite backup, preconditions, receipts and checkpoints in the shared core (FR-006).
- [x] T018 Write failing CLI tests for inventory and reviewed apply commands.
- [x] T019 Expose inventory and reviewed apply commands in `chatgpt_archive/cli.py`.
- [x] T020 Verify dry run leaves the database unchanged and restore a disposable backup after an interrupted apply.

## Phase 4 - Selected path and typed transcript (US3, FR-008, FR-009, FR-010)

- [x] T021 Write failing graph tests for edits, structural nodes, missing parents and cycles in `tests/unit/test_conversation_path.py`.
- [x] T022 Implement selected path projection and deterministic fallback in the shared core, retaining alternate nodes.
- [x] T023 Write failing API tests for typed content, source diagnostics, revision-specific branch bodies and attachments in `tests/api/test_conversation_source.py`.
- [x] T024 Update `api/models/responses.py`, `api/services/archive_service.py`, `api/services/formatting_service.py` and source routes to expose typed messages and revision-specific nodes.
- [x] T025 Write failing component tests for selected paths, alternate branches, mixed parts and unknown fallbacks in `web/__tests__/components/`.
- [x] T026 Align `web/src/types/index.ts`, `web/src/services/api.ts` and conversation components with the API contract.
- [x] T027 Run TypeScript checks and verify selected paths and branch bodies in the built-in VS Code browser with disposable data.

## Phase 5 - Files and citations (US4, FR-003, FR-009)

- [x] T028 Write failing tests for original names, multiple references, missing bytes, MIME signatures and conflicts in `tests/unit/test_media_recovery.py`.
- [x] T029 Extend asset associations and name mapping in `chatgpt_archive/media.py` and `chatgpt_archive/recovery.py`.
- [x] T030 Write failing API and component tests for citation types and unavailable states in `tests/api/test_media.py` and `web/__tests__/components/`.
- [x] T031 Update media and formatting services and the transcript components to use preserved associations.
- [x] T032 Verify image order, names, citations and missing notices through the API and built-in VS Code browser.

## Phase 6 - Auxiliary records (US5, FR-002, FR-011)

- [x] T033 Write failing tests for library, Codex, shared chat, feedback, group chat and site records in `tests/unit/test_auxiliary_records.py`.
- [x] T034 Implement corpus indexing and provenance links in the core, retaining unknown members without execution.
- [x] T035 Write failing tests for account data exclusion and paginated read views in `tests/api/test_auxiliary_records.py`.
- [x] T036 Add API read routes and response models for supported corpora, enforcing corpus and field allowlists.
- [x] T037 Write failing UI tests for corpus browsing.
- [x] T038 Add corpus views using the shared client in `web/src/app/`.
- [x] T039 Verify unknown records remain retrievable and account data stays outside ordinary search.

## Phase 7 - Delivery validation

- [x] T040 Run focused Python suites and the relevant existing regression suites.
- [x] T041 Run `cd web && npx tsc --noEmit`, component tests and built-in VS Code browser checks.
- [x] T042 Validate the relevant Docker Compose setup with a disposable database and mounted source.
- [x] T043 Compare source and imported counts and hashes on a local disposable export. Record gaps without publishing private content.
- [x] T044 Review constitution gates, update operator documentation and prepare a separate live reconciliation proposal.

## Dependencies

Phase 1 precedes Phase 2. Phase 3 requires source revision storage. Phase 4
requires preserved graphs. Phase 5 requires source membership and can run
alongside Phase 4 once shared types settle. Phase 6 requires member inventory
and can run alongside transcript work. Phase 7 follows all selected phases.
No task authorises a live backfill.


See [validation results](validation.md) and the
[live reconciliation proposal](live-reconciliation-proposal.md).
