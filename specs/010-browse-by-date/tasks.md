# Tasks: Browse Chats by Date

**Input**: Design documents from `/specs/010-browse-by-date/`
**Prerequisites**: plan.md ✓, spec.md ✓, research.md ✓, data-model.md ✓, quickstart.md ✓, contracts/date-browsing.openapi.yaml ✓

**Tests**: Tests are first-class tasks for this feature. For each slice, write the failing test first, implement until it passes, then keep the broader validation tasks in the final phase.

**Organization**: Tasks grouped by user story for independent implementation

## Format: `[ID] [P?] [Story?] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story (US1-US4) - Setup/Foundational/Polish phases have no story label
- Task IDs are stable references; tasks may appear in dependency order instead of strict numeric order within a phase
- Task IDs may include suffix letters when a test-first task is inserted without renumbering later tasks
- Exact file paths included in descriptions

## TDD Guardrails

- Add or update the narrowest failing test before changing production code for a task
- Keep backend query and router behavior covered in pytest before wiring the frontend
- Cover frontend state and rendering in Vitest before relying on end-to-end checks
- Use Playwright to lock the user-visible flow only after the underlying unit/integration tests exist
- Do not mark a task complete until its new or updated tests pass locally

---

## Phase 1: Setup

**Purpose**: Expose the new date mode in the existing web shell and establish the route/file surfaces the feature will use.

- [x] T001 Add a separate date-browsing navigation entry in web/src/components/layout/Sidebar.tsx
- [x] T002 Create the separate date-browsing page scaffold in web/src/app/date/page.tsx
- [x] T003 [P] Define date-browsing frontend models and expanded date sort enums in web/src/types/index.ts

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Establish the shared API, query, storage, and CLI primitives that all user stories rely on.

**Readiness gate**: Complete each shared prerequisite before the story work that depends on it. T011a and T014 are prerequisites for implementing US2 query behavior; T013 remains required for CLI parity and feature-wide CLI validation, but does not block the US2 web/API slice.

- [x] T004a Add failing backend contract tests for calendar params, date-sort validation, and response shapes in api/tests/test_conversations.py, api/tests/test_search.py, tests/integration/test_api_conversations.py, and tests/integration/test_api_search.py
- [x] T004 Extend date-aware request models for calendar params and search sort fields in api/models/requests.py
- [x] T005 [P] Extend response models for calendar periods, day buckets, unknown-date groups, and updated search metadata in api/models/responses.py
- [x] T006 [P] Extend shared sort validation to accept initiated_date and updated_date in api/middleware/validation.py and router allow-lists
- [x] T007 [P] Add date-browsing query keys in web/src/hooks/queryKeys.ts
- [x] T008a [P] Add failing frontend service and request-mapping tests for timezone propagation and date-browse query keys in web/__tests__/services/api.test.ts, web/__tests__/mocks/handlers.ts, and new web/__tests__/hooks/useDateBrowse.test.ts
- [x] T008 [P] Capture the viewer's IANA timezone in the web client and centralize date-browsing request mapping in web/src/lib/timezone.ts and web/src/services/api.ts
- [x] T009 [P] Add date-browsing API client methods and date-sort request mapping in web/src/services/api.ts
- [x] T010 Add update-time sort index coverage for date browsing in chatgpt_archive/db.py
- [x] T011a Add failing shared-library tests for timezone bucketing, updated-date ordering, unknown-date grouping, and deterministic pagination in tests/unit/test_search.py and tests/test_cli.py
- [x] T011 Implement timezone-aware initiated-date bucketing, updated-date sorting, and unknown-date query helpers in chatgpt_archive/search.py
- [x] T012 Implement date-browsing service adapters and sort alias handling in api/services/archive_service.py
- [x] T013 Add CLI subcommands or flags for date browsing and date-based sorting in chatgpt_archive/cli.py
- [x] T014 Implement deterministic ordering and pagination for day-detail and unknown-date result sets in chatgpt_archive/search.py and api/services/archive_service.py

**Checkpoint**: Shared primitives are ready for stories whose direct prerequisites are complete. T011a and T014 gate US2 range-query implementation; T013 remains a feature-wide CLI validation prerequisite.

---

## Phase 3: User Story 1 - Browse Chats on a Calendar (Priority: P1) 🎯 MVP

**Goal**: Deliver a separate calendar-style date-browsing mode that shows dated conversation buckets and an explicit unknown-date group.

**Independent Test**: Open the date-browsing mode, select a day with known conversations, verify that dated results and the unknown-date group are both reachable without entering a keyword query, and confirm returning to the broader browsing surface preserves orientation.

### Implementation for User Story 1

- [x] T015a [US1] Add failing API and integration tests for calendar, by-date, and unknown-date endpoints in api/tests/test_conversations.py and tests/integration/test_api_conversations.py
- [x] T015 [US1] Add calendar, by-date, and unknown-date endpoints to api/routers/conversations.py
- [x] T016a [P] [US1] Add failing hook and component tests for date-browse loading, day selection, unknown-date access, and conversation-open affordances in new web/__tests__/hooks/useDateBrowse.test.ts, new web/__tests__/components/DateBrowseCalendar.test.tsx, and new web/__tests__/components/DateBrowseResults.test.tsx
- [x] T016 [P] [US1] Create the date-browse hook for calendar, day, and unknown-date queries in web/src/hooks/useDateBrowse.ts
- [x] T017 [P] [US1] Create the calendar month/week view component in web/src/components/search/DateBrowseCalendar.tsx
- [x] T018 [P] [US1] Create the date result list and unknown-date group component, including conversation-open affordances, in web/src/components/search/DateBrowseResults.tsx
- [x] T019 [US1] Export date-browse UI components in web/src/components/search/index.ts
- [x] T020a [US1] Add failing Playwright coverage for entering date mode, opening a day result, reaching the unknown-date group, and returning to the broader browse flow in new web/__tests__/e2e/date-browse.spec.ts
- [x] T020 [US1] Compose the dedicated /date browsing mode, make the unknown-date group reachable, and preserve the last broader browsing destination in web/src/app/date/page.tsx and web/src/components/layout/Sidebar.tsx

**Checkpoint**: User Story 1 should provide a usable calendar-style browse mode on its own and return to the prior broader browsing surface without losing orientation

---

## Phase 4: User Story 2 - Narrow to a Time Window (Priority: P2)

**Goal**: Let users constrain calendar browsing to a selected date range and handle empty ranges clearly.

**Independent Test**: Apply a start date, an end date, or both in date mode and verify that only matching initiated-date conversations remain visible while empty ranges show a clear recovery path.

### Implementation for User Story 2

- [X] T021a [US2] Add failing API and integration tests for one-sided and two-sided ranges, inclusive local-date bounds, invalid or reversed ranges, constrained calendar/day results, unaffected unknown-date results, and empty-range behavior in api/tests/test_conversations.py and tests/integration/test_api_conversations.py
- [X] T021b [P] [US2] Add failing shared-library range tests for optional bounds, inclusive timezone-aware filtering, empty results, and filtering before pagination in tests/unit/test_search.py
- [X] T021 [US2] Reject invalid dates, timezones, and reversed ranges in the calendar and by-date endpoints in api/routers/conversations.py
- [X] T022a [P] [US2] Add failing frontend tests for one-sided and two-sided range state, reset behavior, clearing a selected day outside the range, keeping the unknown-date group accessible, and empty-state recovery in new web/__tests__/components/DateBrowseRangeFilter.test.tsx and new web/__tests__/hooks/useDateBrowse.test.ts
- [X] T022 [US2] After T011a and T014, extend initiated-date queries with inclusive, timezone-aware range filtering before deterministic pagination in chatgpt_archive/search.py
- [X] T023 [US2] Propagate optional range bounds through calendar and day-result service methods in api/services/archive_service.py; keep unknown-date results independent of the range
- [X] T024 [P] [US2] Create date-range controls supporting a start bound, end bound, or both in web/src/components/search/DateBrowseRangeFilter.tsx
- [X] T025 [US2] Export date range controls in web/src/components/search/index.ts
- [X] T026 [US2] Wire range state, reset behavior, clear an out-of-range selected day, and provide explicit empty-state recovery while keeping the unknown-date group accessible in web/src/app/date/page.tsx

**Checkpoint**: User Stories 1 and 2 should support approximate-timeframe discovery without keyword search

---

## Phase 5: User Story 3 - Order Other Search Results by Date (Priority: P3)

**Goal**: Add initiated-date and last-updated ordering to the existing conversation list and search views outside the dedicated date mode.

**Independent Test**: In the conversation list and search pages, switch between initiated-date and last-updated sorting and verify that results reorder correctly without changing the active mode.

### Implementation for User Story 3

- [X] T027a [US3] Add failing API and integration tests for initiated-date and updated-date ordering in api/tests/test_search.py, api/tests/test_conversations.py, tests/integration/test_api_search.py, and tests/integration/test_api_conversations.py
- [X] T027 [US3] Accept initiated-date and updated-date ordering in api/routers/search.py
- [X] T028 [US3] Accept initiated-date and updated-date ordering in api/routers/conversations.py
- [X] T029 [US3] Extend non-date sort execution for initiated-date and updated-date ordering in api/services/archive_service.py
- [X] T030a [P] [US3] Add failing hook, service, and page tests for date-sort labels and request propagation in web/__tests__/hooks/useSearch.test.ts, web/__tests__/hooks/useConversations.test.ts, web/__tests__/services/api.test.ts, and new web/__tests__/components/DateSortControls.test.tsx
- [X] T030 [P] [US3] Update search hook request state for initiated-date and updated-date ordering in web/src/hooks/useSearch.ts
- [X] T031 [P] [US3] Update conversation list hook sort options for initiated-date and updated-date ordering in web/src/hooks/useConversations.ts
- [X] T032a [US3] Add failing Playwright coverage for initiated-date and updated-date sorting in web/__tests__/e2e/home.spec.ts and web/__tests__/e2e/search.spec.ts
- [X] T032 [US3] Add clearly labeled initiated-date and updated-date sort controls to the conversation list page in web/src/app/page.tsx
- [X] T033 [US3] Add clearly labeled initiated-date and updated-date sort controls to the search page in web/src/app/search/page.tsx

Verification note: New API coverage uses the canonical `tests/api/` directory; `api/tests/test_search.py` does not exist. Sort enums and conversation hook/client forwarding were already present; the tests verify those paths without duplicating their implementation.

**Checkpoint**: User Story 3 should improve date-based discovery even when users stay in existing non-date modes

---

## Phase 6: User Story 4 - Move Between Nearby Dates (Priority: P4)

**Goal**: Support adjacent period navigation while preserving the user’s selected date-range context in date mode.

**Independent Test**: Navigate to the previous and next month or week from the date-browsing mode and verify that the selected context updates correctly while any active range filter is preserved.

### Implementation for User Story 4

- [X] T034a [US4] Add failing API and integration tests for adjacent period navigation and preserved range context in api/tests/test_conversations.py and tests/integration/test_api_conversations.py
- [X] T034 [US4] Add adjacent period calculation and preserved selected-day metadata to calendar queries in chatgpt_archive/search.py
- [X] T035 [US4] Expose previous and next period navigation through date-browsing service methods in api/services/archive_service.py
- [X] T036 [US4] Accept adjacent period navigation inputs in api/routers/conversations.py
- [X] T037a [P] [US4] Add failing component and end-to-end tests for previous and next period navigation with preserved range state in new web/__tests__/components/DateBrowsePeriodNav.test.tsx and new web/__tests__/e2e/date-browse.spec.ts
- [X] T037 [P] [US4] Create previous and next period navigation controls in web/src/components/search/DateBrowsePeriodNav.tsx
- [X] T038 [US4] Export period navigation controls in web/src/components/search/index.ts
- [X] T039 [US4] Wire adjacent navigation and preserved range context into web/src/app/date/page.tsx

**Checkpoint**: All user stories should now be independently usable and cumulatively support full date-based discovery

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Align docs and validate the implemented API and web workflows while confirming the CLI surface remains usable and documented.

- [X] T040 [P] Update API documentation for calendar and date sort endpoints in docs/API.md
- [X] T041 [P] Update CLI and product overview documentation for date browsing in README.md
- [X] T042 [P] Update command and usage references for date browse and date sort options in docs/USAGE.md
- [X] T043 Run the manual API and web validation flow in specs/010-browse-by-date/quickstart.md, including unknown-date access and return-to-browse behavior
- [X] T044 Run CLI smoke checks for date-browse and date-sort commands and record the exact working invocations in docs/USAGE.md
- [X] T045 Run the focused backend, frontend, and end-to-end commands listed in specs/010-browse-by-date/quickstart.md and record pass/fail results alongside any follow-up notes
- [X] T046 Measure date-period query time, day-detail query time, and adjacent-period navigation responsiveness against the thresholds in specs/010-browse-by-date/plan.md, and record the results in specs/010-browse-by-date/quickstart.md

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion. Each story must complete its direct shared prerequisites before implementation; T013 must be complete before feature-wide CLI validation.
- **User Story 1 (Phase 3)**: Depends on the shared query, API, and client primitives in T004-T012; its remaining story tasks are marked complete.
- **User Story 2 (Phase 4)**: Depends on User Story 1. US2 query implementation T022 also depends on shared-library tests T011a and deterministic pagination T014; T013 is required before feature-wide CLI validation, not before the web/API story slice.
- **User Story 3 (Phase 5)**: Depends on Foundational completion and can proceed independently of User Story 2
- **User Story 4 (Phase 6)**: Depends on User Story 1 and User Story 2 because adjacent navigation must preserve date-mode and range context
- **Polish (Phase 7)**: Depends on all desired user stories being complete

### User Story Dependencies

- **US1 (P1)**: Starts after shared query, API, and client primitives in T004-T012 - establishes the separate date mode
- **US2 (P2)**: Range tests may be authored after US1; range-query implementation starts after T011a and T014 so filtering builds on tested shared semantics and deterministic pagination
- **US3 (P3)**: Starts after Foundational - extends existing non-date search/list views
- **US4 (P4)**: Starts after US1 and US2 - builds adjacent navigation on top of date mode state

### Dependency Graph

```text
Phase 1 Setup
    ↓
Phase 2 Foundational
    ↓
 ┌───────┴────────┐
 ↓                ↓
US1              US3
 ↓
US2
 ↓
US4
    ↓
Phase 7 Polish
```

### Within Each User Story

- Add the narrowest failing tests before the production task they cover
- Shared query/service work before router exposure when a story touches both layers
- Router and API client work before page composition
- Components before page integration
- End-to-end coverage after the underlying pytest and Vitest slices are already passing
- Each story should be validated at its checkpoint before moving to the next dependent story, and the final phase should capture the exact validation evidence and command outcomes

---

## Parallel Examples

### Parallel Example: User Story 1

```text
T016 [US1] Create the date-browse hook in web/src/hooks/useDateBrowse.ts
T017 [US1] Create the calendar month/week view component in web/src/components/search/DateBrowseCalendar.tsx
T018 [US1] Create the date result list and unknown-date group component in web/src/components/search/DateBrowseResults.tsx
```

### Parallel Example: User Story 2

```text
T022 [US2] Extend initiated-date queries in chatgpt_archive/search.py
T024 [US2] Create range filter controls in web/src/components/search/DateBrowseRangeFilter.tsx
```

### Parallel Example: User Story 3

```text
T030 [US3] Update search hook request state in web/src/hooks/useSearch.ts
T031 [US3] Update conversation list hook sort options in web/src/hooks/useConversations.ts
```

### Parallel Example: User Story 4

```text
T035 [US4] Expose previous and next period navigation in api/services/archive_service.py
T037 [US4] Create period navigation controls in web/src/components/search/DateBrowsePeriodNav.tsx
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: Confirm the separate date mode can open a conversation from a selected day and surface the unknown-date group
5. Demo the MVP before layering on range filters, non-date sort expansion, and adjacent navigation

### Incremental Delivery

1. Setup + Foundational establish the reusable date semantics across CLI, API, and web
2. Add User Story 1 to deliver the first user-visible date-browsing workflow
3. Add User Story 2 to make approximate timeframe discovery practical
4. Add User Story 3 to improve date-based discovery in existing search/list screens
5. Add User Story 4 to complete adjacent period exploration and context preservation
6. Finish with documentation and quickstart validation

### Parallel Team Strategy

1. One developer can complete backend shared date semantics while another prepares the date-mode UI shell during Setup/Foundational work
2. After Foundational completion, one developer can own US1 while another starts US3 because it does not depend on date-mode range work
3. Once US1 lands, US2 and then US4 can layer on the date-mode experience without blocking the already-independent non-date sort improvements

---

## Notes

- [P] tasks touch different files and can be worked concurrently
- All tasks use exact file paths so they are directly executable
- TDD is the default approach for this feature: fail a narrow test first, implement, then widen validation at the checkpoint and final phase

## Phase 8 — Design refinements

Use the [design decision trace](spec.md#decision-trace-from-the-design-discussion) and [acceptance matrix](quickstart.md#design-decision-acceptance-matrix) alongside the outcomes below. For each test task, record the scenario, expected result and observed failure before changing the behavior. For each delivery task, link the passing checks and record any walkthrough observations needed for layout or interaction. If a check already passes, record the existing coverage and establish a failing check for the remaining behavior before changing it. Leave a delivery task open while any of its acceptance outcomes are unverified.

- [ ] T050 [US6] Establish failing calendar and selection checks against T051 and T052. Use populated and empty dates, a saved URL with the visible month different from the selected day, and a range crossing a year boundary. Exercise the initial calendar, navigation, both range input methods and clearing.
- [ ] T051 [US6] Open the current local month with a selection prompt on a fresh visit. Keep the calendar compact with unboxed dates and a small daily count beneath populated dates only. Use five subtle shades from the existing app palette for activity without a legend, with a distinct non-colour cue for day and range selection. Provide previous and next arrow icons, separate month and year dropdowns, and Today to return to the current local month. (Q1, Q9–Q10, Q24, Q27–Q29)
- [ ] T052 [US6] Show a populated day's chats and the selected date in the right column. Empty days do not open results in normal mode. Keep the calendar visible and highlight an active range. Keep the selection and results when changing months or pressing Today, and restore both the visible month and the day or range from the URL on refresh. In explicit **Select range** mode, accept two dates across months or years, including empty days, normalize reversed endpoints and apply immediately after the second date. Typed From/To bounds apply only on **Apply**, are inclusive, allow either bound to be omitted and reject reversed bounds with a clear error. Show the applied range above the results in place of day results. **Clear range** removes it, and selecting a populated day replaces it. (Q2, Q5–Q6, Q11–Q13, Q21–Q23, Q25–Q26, Q30–Q33)
- [X] T053 [US5] Establish failing query and API checks against T054. Use dated chats inside, on and outside the bounds, undated chats, and tied started times that cross a page boundary. Assert the exact conversation IDs and order for two bounds and for each open-bound case.
- [X] T054 [US5] Return every matching dated chat within the inclusive local started-date bounds, including either open-bound case. Return days newest first and chats within each day by latest started time first, with a stable tie order across pages. (Q5, Q7–Q8, Q39)
- [ ] T055 [US5] Establish a failing results-view check against T056. Follow a range through multiple pages, including a day split across pages, and compare the displayed IDs and order with the expected full range.
- [ ] T056 [US5] Load the entire selected range in the right column through successive pages. Keep a day together across page boundaries and preserve group and chat order without dropping or duplicating rows. (Q5, Q7–Q8)
- [ ] T057 [US5] Establish failing date-results checks against T058. Supply rows with and without generated previews, an active range with undated chats in the archive, and groups with dates on both sides of the relative-label cutoffs. Verify collapse and state retention during navigation.
- [ ] T058 [US5] Show compact unboxed rows with the title and existing started time on the first two lines. Show a supplied generated preview as a truncated third line, and omit that line when no generated value exists. Keep the **Unknown date** link and count below the calendar independent of the active range. Start groups expanded, make the whole heading an accessible toggle with a subtle chevron and count, and remember each group's state during navigation. Label groups **Today**, **Yesterday**, weekday names for two through seven days ago, and full dates for older groups. (Q3–Q4, Q15–Q16, Q34–Q38, Q39, Q41)
- [ ] T059 [US7] Establish failing sidebar checks against T060. Use chats with differing started and updated dates, missing and invalid updated timestamps, an active chat, and a date group split across pages. Check group ordering, headings, collapse state, row timestamps and previews.
- [ ] T060 [US7] Group sidebar chats by last-updated local date, newest first, and show the updated time used for grouping. Keep groups together across pages and place missing or invalid updated timestamps in a final **Unknown date** group. Use the same heading labels, expanded defaults, chevron, count, whole-heading toggle and retained collapse state as date results. Use the same title, time and optional one-line generated preview with tighter spacing, and a subtle accent background for the active chat. (Q35–Q42)
- [ ] T061 [US5] Establish failing navigation checks against T062. Open a chat from a later loaded page in date browsing, Search and the sidebar, with source state changed from its defaults. Also exercise direct links and unsafe return destinations.
- [ ] T062 [US5] Open chats in the current page. Place a slender return button below the left-aligned title and label it with the originating view, including **Search results** for Search. Restore the source URL, filters, loaded position, group expansion and scroll when the button is used. Direct links return to **Conversations**. Accept only safe internal return destinations. (Q17–Q20)
- [ ] T063 [US6] Establish failing checks against T064 at desktop and narrow widths. On mobile, operate the calendar controls and collapse toggle using the keyboard and verify visible focus.
- [ ] T064 [US6] Keep the calendar and results side by side where space permits. Stack them on narrow screens, with a collapsible calendar, keyboard-operable controls and visible focus. (Q1, Q14)
- [ ] T065 Record Phase 8 results in [quickstart.md](quickstart.md) against Q1–Q42 and T050–T064. Run focused Python and frontend checks, TypeScript and Playwright, build the frontend, and use the built-in VS Code browser for visual validation of the running local feature at desktop and mobile viewport sizes. Run relevant cross-service checks, including Docker Compose when cross-service behavior changes. Record commands or walkthrough steps, observed results and any unresolved gaps.

### Refinement dependencies

T050 precedes T051 and T052. T053 precedes T054, then T055 precedes T056. T057 and T058 follow the range result work. T059 precedes T060, which reuses the grouped presentation from T058. T061 precedes T062. T063 precedes T064. T065 follows all refinement outcomes.

### Scope

Generated preview creation and storage remain deferred. Verify conditional display with supplied test values. Omit the third line when no generated value exists.
