# Tasks: Restore All Conversations and Keyword Search with Full Stops

**Inputs** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [API contract](contracts/browse-search.openapi.yaml), [quickstart](quickstart.md)\
**Notation** — `[P]` marks tasks that can run independently on separate files. Test entries target regressions specific to the two reported failures.

**Scope** — These boxes track verification and integration from main `f4e56bc`. The separate implementation candidate `0d46c03` includes earlier test reports. Inspect its diff first and reuse existing work wherever it meets the requirement. Confirm each task on the integration revision before marking it complete.

## Phase 1 — Baseline

- [x] T001 Prepare an isolated Python 3.11 and web test environment using `.github/workflows/test.yml` and the fixture approach in `specs/008-fix-browse-search/quickstart.md`. Record the baseline HTTP 422 for the old **All** request and HTTP 400 for `dot.`. Keep the live archive out of test fixtures.

## Phase 2 — User Story 1, browse all conversations (P1)

**Independent test** — Reach all 205 unfiltered and all 200 tagged conversations through **All** on the fixture, including the last row in each. Recover from a later batch failure and return to **Pages**.

### Regression tests

- [x] T002 [P] [US1] Add contract-level tests in `tests/integration/test_api_conversations.py` for the 100-row maximum, tied and null-valued sort keys across batches, tag filtering, and complete and partial final batches. Check returned IDs in both directions. (FR-001)
- [x] T003 [P] [US1] Add tests in `web/__tests__/services/api.test.ts` and `web/__tests__/hooks/useConversations.test.ts` for structured and string errors, empty or unknown error bodies, bounded offsets, completion at the given total or an empty page, all 10,001 distinct IDs in 101 simulated batches with no extra request, and stale responses after scope changes. (FR-001, FR-002, FR-003)
- [x] T004 [P] [US1] Add a deterministic browser regression in `web/__tests__/e2e/home.spec.ts` covering the actual **All** toggle, progressive scrolling, switching sort and tag with a pending load, switching to **Pages**, beginning and later failures and their retry, and bulk-selection scope plus export IDs. Include zero and below-threshold scopes in **All**. (FR-001, FR-002, FR-003, FR-004)

### Implementation

- [x] T005 [P] [US1] Add a stable SQLite ID tie-break to `list_conversations` and `list_conversations_by_tag` in `chatgpt_archive/db.py`, preserving primary and null ordering. Leave endpoint limits in `api/routers/conversations.py` in place. Verify against T002. (FR-001)
- [x] T006 [P] [US1] In `web/src/services/api.ts`, format validation arrays and string failures with a safe status fallback. Allow the conversation list call to pass an abort signal to fetch. Verify the client portion of T003. (FR-002, FR-003)
- [x] T007 [US1] Add a separately keyed bounded infinite query in `web/src/hooks/useConversations.ts` and `web/src/hooks/queryKeys.ts`. Derive the next offset from the returned page, stop correctly, propagate cancellation, and prevent accidental refetch of the full chain on focus or reconnect. Keep it in the existing invalidation namespace. Verify the hook portion of T003. Depends on T006. (FR-001, FR-002, FR-003)
- [x] T008 [US1] Connect the **All** view in `web/src/app/page.tsx` and `web/src/components/conversations/VirtualizedConversationList.tsx` to lazy tail loading. Reset scroll and query scope on active sort or filter changes, keep **Pages** and targeted retry accessible, retain loaded rows on a later failure, and apply the checkbox to loaded rows with clear labeling. Verify T004. Depends on T005 and T007. (FR-001, FR-002, FR-003, FR-004)

## Phase 3 — User Story 2, search with full stops (P1)

**Independent test** — Search the same messages through the API and CLI with `dot`, `dot.`, and `config.json`. Confirm expected IDs, the full-stop-only error and the existing explicit syntax behavior.

### Regression tests

- [x] T009 [P] [US2] Extend `tests/unit/test_search.py` with sentence-ending dots, dotted phrases with positive and nonadjacent controls, an operator-shaped segment inside a dotted term, separated punctuation and dot-only errors. Keep controls for phrase, Boolean grouping, proximity, prefix, keyword filters and deterministic hybrid keyword behavior. (FR-005, FR-006)
- [x] T010 [P] [US2] Extend `tests/test_cli.py` and `tests/integration/test_api_search.py` with expected IDs for all plain examples and explicit syntax controls, existing search sorting and pagination, the CLI exit and API 400 for full-stop-only input, and a semantic-only raw-input control with a stubbed provider. (FR-005, FR-006)
- [x] T011 [P] [US2] Add a fixture-backed keyword search in `web/__tests__/e2e/search.spec.ts` that submits `dot.` through the normal UI and verifies a known result. Compare result link IDs for all plain examples, adjacent and nonadjacent compounds and the explicit syntax controls in the quickstart. Confirm `...` shows a readable field error message from the API. (FR-005, FR-006)

### Implementation

- [x] T012 [US2] Prepare full stops in the plain-term branch of `chatgpt_archive/search.py`. Keep valid explicit syntax and bind the prepared query through the existing MATCH path. Preserve the raw input, filters, ordering, pagination and semantic-only path. Verify T009–T011. (FR-005, FR-006)

## Phase 4 — Final verification

- [x] T013 Run the focused backend and frontend suites, lint and the fixture-backed browser checks in `specs/008-fix-browse-search/quickstart.md`. Confirm stable traversal, retry, legacy **Pages**, selection/export and all keyword cases. Record results for SC-001 through SC-003. Depends on US1 and US2.
- [x] T014 Run the 500 ms keyword benchmark and the browser startup and DOM-window checks in `specs/008-fix-browse-search/quickstart.md`. Record representative timings, match verification and request behavior. Depends on T008 and T012.

## Dependencies and execution order

- T001 precedes both stories. US1 and US2 are independent.
- Write and run each story's regression checks against baseline before changing its behavior. Existing behavior controls may already pass.
- US1 implementation proceeds with T005 and T006 in parallel, then T007 after T006, then T008 after T005 and T007.
- US2 implementation is T012 after the regression checks are prepared. T013 and T014 are the final evidence gates.

## Coverage

| Requirement | Implementation | Regression and acceptance |
| --- | --- | --- |
| FR-001 Complete and stable All | T005, T007, T008 | T002, T003, T004, T013, T014 |
| FR-002 Scope and Pages | T006, T007, T008 | T003, T004, T013 |
| FR-003 Errors and retry | T006, T007, T008 | T003, T004, T013 |
| FR-004 Selection and export | T008 | T004, T013 |
| FR-005 Plain full stops | T012 | T009, T010, T011, T013, T014 |
| FR-006 Existing semantics | T012 | T009, T010, T011, T013 |

## Local verification on 2026-12-20

Tested the working tree on `008-browse-search-planning` based on `f4e56bc`. The application changes match `0d46c03` under `chatgpt_archive/` and `web/src/`. The test additions extend that candidate. No deployment was performed.

- **Baseline** — Original diagnosis confirmed HTTP 422 for limit 10,000 and HTTP 400 for `dot.`. Before applying the candidate, four focused Python tests and five web tests failed, including dotted search and tagged descending traversal.
- **SC-001** — API tests checked exact IDs for 205 unfiltered and 200 tagged rows in both directions. The hook verified all 10,001 IDs across 101 requests, including termination. Chrome rendered fewer than 30 conversation links on initial load before the second batch and reached row 205.
- **SC-002** — Chrome verified readable initial 422 and later 429 errors, retry at the failed offset, earlier rows retained, export of the first 100 selected IDs, pending scope changes and return to Pages.
- **SC-003** — All 11 shared cases returned the expected IDs in the API, CLI and browser. Dot-only input produced the expected readable error. Unit and integration tests covered hybrid keyword matching and unchanged semantic input.
- **Performance** — macOS 27.3 arm64, SQLite 3.50.4, 64,000 synthetic messages, three warm-ups and 20 measured runs per query. Correct result IDs throughout. Nearest-rank p95 was 0.041 ms for `rare.term` (one message), 20.896 ms for `common.` (every message) and 0.054 ms for `missing.term` (none). All were below 500 ms.
- **Suites** — Python 3.11.14, `python -m pytest tests/ api/tests/ -q --tb=short` passed 373 tests. Node 20.20.2, `vitest run` passed 106. Three focused Playwright tests passed with local Chrome, webpack on port 3030 and the fixture API on port 18008. TypeScript `tsc --noEmit --incremental false`, ESLint on changed files and `git diff --check` passed.
- **Existing lint issues** — Web-wide ESLint reported two set-state-in-effect errors at `web/src/app/date/page.tsx` lines 27 and 56, and three unused-variable warnings in embeddings, favorites and tags browser tests. All four files are unchanged.
