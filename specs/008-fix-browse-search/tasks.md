# Tasks: Restore All Conversations and Keyword Search with Full Stops

**Inputs** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [API contract](contracts/browse-search.openapi.yaml), [quickstart](quickstart.md)  
**Notation** — `[P]` marks tasks that can run independently on separate files. Test entries target regressions specific to the two reported failures.

## Phase 1 — Baseline

- [x] T001 Prepare an isolated Python 3.11 and web test environment using `.github/workflows/test.yml` and the fixture approach in `specs/008-fix-browse-search/quickstart.md`. Record the baseline HTTP 422 for the old **All** request and HTTP 400 for `dot.`. Keep the live archive out of test fixtures.

## Phase 2 — User Story 1, browse all conversations (P1)

**Independent test** — Reach all 205 unfiltered and all 200 tagged conversations through **All** on the fixture, including the last row in each. Recover from a later batch failure and return to **Pages**.

### Regression tests

- [x] T002 [P] [US1] Add contract-level tests in `tests/integration/test_api_conversations.py` for the 100-row maximum, tied and null-valued sort keys across batches, tag filtering, and complete and partial final batches. Check returned IDs in both directions. (FR-001)
- [x] T003 [P] [US1] Add tests in `web/__tests__/services/api.test.ts` and `web/__tests__/hooks/useConversations.test.ts` for structured and string errors, empty or unknown error bodies, bounded offsets, completion at the given total or an empty page, no 10,000-row cutoff, and stale responses after scope changes. (FR-001, FR-002, FR-003)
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
- [x] T010 [P] [US2] Extend `tests/test_cli.py` and `tests/integration/test_api_search.py` with expected IDs for dotted and undotted queries, existing search sorting and pagination, the CLI exit and API 400 for full-stop-only input, and a semantic-only raw-input control with a stubbed provider. (FR-005, FR-006)
- [x] T011 [P] [US2] Add a fixture-backed keyword search in `web/__tests__/e2e/search.spec.ts` that submits `dot.` through the normal UI and verifies a known result. Confirm `...` shows a readable field error message from the API. (FR-005, FR-006)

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

## Local verification

- Baseline reproduced HTTP 422 for the old oversized request and HTTP 400 for dotted keyword search against the running version.
- Python 3.11 passed all 372 tests. The API fixture verified exact IDs across 205 unfiltered and 200 tagged rows in both directions. The search suite verified the shared keyword, CLI, hybrid and semantic-only paths.
- Node 20 passed all 106 Vitest tests, TypeScript checking and ESLint on the changed web files. Repository-wide ESLint still reports two existing hooks-rule errors in `web/src/app/date/page.tsx`.
- Three focused Playwright tests passed in local headless Chrome with a webpack-served frontend. They exercised first-batch rendering, the virtual DOM window, 422 and 429 recovery, export selection, scope changes during a pending load and dotted search against the isolated API.
- On macOS 27.3 arm64 with SQLite 3.50.4, the 64,000-message benchmark verified expected result IDs and measured p95 times of 0.040 ms (rare), 0.219 ms (common) and 0.021 ms (absent).
