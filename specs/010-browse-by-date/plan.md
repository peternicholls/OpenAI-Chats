# Implementation Plan: Browse Chats by Date

**Branch**: `010-browse-by-date` | **Date**: 2026-05-01 | **Spec**: [spec.md](spec.md)
**Input**: Feature specification from `/specs/010-browse-by-date/spec.md`

## Summary

Add a separate date-browsing mode to the existing web archive experience, backed by FastAPI read endpoints and shared archive query logic that group conversations by initiated date in the viewer's local timezone. The implementation also extends existing search and conversation-list flows so non-date modes can order results by initiated date or last updated date, while conversations without usable initiated timestamps remain reachable through an explicit unknown-date group.

## Technical Context

**Language/Version**: Python 3.11 for API backend, Python 3.10+ for shared library, TypeScript 5 with React 19 / Next.js 16 for frontend  
**Primary Dependencies**: FastAPI, Pydantic 2, sqlite3/FTS5, React Query, date-fns, react-day-picker, shadcn/ui  
**Storage**: Existing SQLite archive database in `chatgpt_archive/db.py`; no new persistence store required  
**Testing**: pytest (`tests/`, `api/tests/`), Vitest + Testing Library (`web/__tests__/`), Playwright (`web/__tests__/e2e/`)  
**Target Platform**: Local-first web app on macOS/Linux/Windows browsers with FastAPI backend  
**Project Type**: web application with shared Python library + API + Next.js frontend  
**Performance Goals**: Date-period and day-detail queries under 500ms for typical local archives; adjacent-period navigation updates under 2s; preserve existing search responsiveness  
**Constraints**: Archive remains source of truth, SQLite stays single-file, underlying date access must remain available to CLI/library surfaces, initiated date is canonical for calendar placement, day boundaries use viewer local timezone, unknown dates must not be inferred  
**Scale/Scope**: Single-user local archives with thousands of conversations, month/week periods and paginated day, range and unknown-date results

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Status | Evidence and delivery condition |
|---|---|---|
| I. Source-of-Truth Boundaries | Planned pass | Existing archive timestamps and shared queries remain authoritative. Preserve public and internal ID boundaries. |
| II. Thin Adapters, Shared Core | Planned pass | Range filtering and ordering live in core; API shapes responses and web uses the shared client. |
| III. Test-Driven Delivery | Planned pass | Observe focused failing tests before each behavior change, then implement and refactor. |
| IV. Clean Code, Small Surfaces, Pragmatic Simplicity | Planned pass | Reuse existing components and tokens. Add only the range read contract needed for paginated ranges. |
| V. End-to-End Validation Before Completion | Planned pass | Run focused tests, TypeScript before rebuild, and local browser checks after rebuild. Validate Docker paths if cross-service or deployment behavior changes. |


**Gate Result**: Conditional planning pass — implementation validation remains required

## Project Structure

### Documentation (this feature)

```text
specs/010-browse-by-date/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── date-browsing.openapi.yaml
└── tasks.md
```

### Source Code (repository root)

```text
chatgpt_archive/
├── cli.py
├── db.py
├── search.py
└── models.py

api/
├── main.py
├── models/
│   ├── requests.py
│   └── responses.py
├── routers/
│   ├── conversations.py
│   └── search.py
├── services/
│   └── archive_service.py
└── tests/
    ├── test_conversations.py
    └── test_search.py

web/
├── src/
│   ├── app/
│   │   ├── page.tsx
│   │   └── search/page.tsx
│   ├── components/
│   │   ├── conversations/
│   │   └── search/
│   ├── hooks/
│   │   ├── queryKeys.ts
│   │   ├── useConversations.ts
│   │   └── useSearch.ts
│   ├── services/api.ts
│   └── types/index.ts
└── __tests__/
    ├── components/
    ├── hooks/
    ├── services/
    └── e2e/
```

**Structure Decision**: Keep the existing three-layer layout: shared Python archive queries in `chatgpt_archive/`, API orchestration in `api/`, and UI state/rendering in `web/`. This satisfies Constitution Principles I, II, and V by centralizing date semantics once and reusing them across CLI/library, API, and web surfaces.

## Phase 0 Research Highlights

- Reuse `react-day-picker` and `date-fns` already present in the frontend rather than introducing a new calendar library.
- Compute calendar buckets server-side from conversation timestamps using a viewer-supplied IANA timezone, so day grouping, filtering, pagination, and unknown-date handling are consistent across clients.
- Introduce dedicated calendar read endpoints while extending existing list/search sorting contracts for initiated-date and updated-date ordering.
- Keep initiated date as the only calendar-placement basis; reserve updated date for sort order only in non-date browsing modes.
- Treat missing initiated timestamps as explicit unknown-date results instead of inferring from updated timestamps.

## Post-Design Constitution Check

| Principle | Status | Evidence and delivery condition |
|---|---|---|
| I. Source-of-Truth Boundaries | Planned pass | Existing archive timestamps and shared queries remain authoritative. Preserve public and internal ID boundaries. |
| II. Thin Adapters, Shared Core | Planned pass | Range filtering and ordering live in core; API shapes responses and web uses the shared client. |
| III. Test-Driven Delivery | Planned pass | Observe focused failing tests before each behavior change, then implement and refactor. |
| IV. Clean Code, Small Surfaces, Pragmatic Simplicity | Planned pass | Reuse existing components and tokens. Add only the range read contract needed for paginated ranges. |
| V. End-to-End Validation Before Completion | Planned pass | Run focused tests, TypeScript before rebuild, and local browser checks after rebuild. Validate Docker paths if cross-service or deployment behavior changes. |


**Post-Design Gate Result**: Conditional planning pass — validate the delivery conditions during implementation

## Complexity Tracking

> No constitutional violations require special justification.

| Aspect | Decision | Justification |
|--------|----------|---------------|
| Calendar UI | Reuse `react-day-picker` | Already installed, accessible, and adequate for month/day selection |
| Date grouping | Server-side bucketing with timezone input | Keeps grouping consistent across web and CLI/API consumers |
| Missing dates | Explicit unknown-date group | Avoids misleading inferred placement |
| Sort expansion | Extend existing list/search endpoints | Minimizes API surface churn while meeting the new behavior |

## Design refinement plan — 2026-12-20

This refinement extends feature 010 on the existing branch. Earlier implementation tasks and their recorded status remain historical. The new tasks are unimplemented planning work.

### Smallest increments

1. Update the date page state and calendar controls, preserving URL state and separation of visible month from selected day or range.
2. Render compact grouped results with collapsible headings, then reuse the presentation in the sidebar with its last-updated grouping.
3. Add source-aware conversation return navigation and restore the source URL, filters, expanded groups and scroll position.

### Layer boundaries

- Extend web/src/app/date/page.tsx and web/src/components/search/DateBrowseCalendar.tsx, DateBrowsePeriodNav.tsx, DateBrowseRangeFilter.tsx and DateBrowseResults.tsx for navigation, range selection and grouped results.
- Extend web/src/components/layout/SidebarConversationList.tsx for updated-date grouping and compact rows. Share small presentation components with date results where useful.
- Update web/src/app/conversation/[id]/page.tsx and source links for a validated internal return destination and slender labelled button below the title.
- Use web/src/hooks/useDateBrowse.ts, useConversations.ts, web/src/services/api.ts and web/src/types/index.ts through existing contracts. Check existing pagination before grouping across page boundaries. Preserve API ownership of date filtering and timezone semantics.
- Generated preview display is conditional on a future explicitly generated value. Do not introduce generation jobs, persistence, model calls or API fields in this cycle. Existing preview excerpts are not generated summaries.

### Interaction and state

Keep the visible calendar month independent of selected day or range. A normal populated-day click replaces a range. Explicit range mode accepts empty boundaries and normalizes reversed endpoints. Typed open bounds remain supported. Today changes the visible month only. The unknown-date link opens the separate group.

Use local calendar dates for headings and grouping, including daylight-saving boundaries. Keep unknown timestamps in an Unknown date group. Deduplicate and merge day groups across loaded pages; a group count must not claim to represent all results unless supplied by the data source. Preserve keyboard access and distinguish selection without relying on colour alone.

### Validation

Write failing Vitest tests before each behavior change and add Playwright coverage for date selection, range navigation, collapse state, sidebar grouping and return navigation. Run TypeScript checks before rebuilding. Verify the UI locally at desktop and mobile widths. Run relevant API or core tests if query contracts change.

### Constitution review

Principles I and II remain satisfied through shared read models and thin adapters. Principle III requires test-first implementation. Principle IV favors existing components and palette. Principle V requires local browser validation after runtime changes. No new infrastructure or storage is planned. Recheck if preview data contracts or server grouping prove necessary.

### Range result data

The planned additive `GET /api/conversations/by-range` contract returns paginated dated summaries in stable descending started-time order. This supports open-ended ranges without fetching each calendar day separately. Group loaded pages by viewer-local day and merge a day across page boundaries. Unknown dates remain separate. The contract is a planning artifact and the endpoint is not implemented by this cycle.

### Restoration and pagination

Keep the source URL and a validated source label with each conversation link. Allow only known same-origin application routes, reject protocol-relative and external URLs, and use Conversations as the fallback. Keep per-view expansion, loaded page offsets and scroll position in session-scoped navigation state. Restore loaded pages before restoring the scroll anchor after rendering. Handle missing cached state by restoring the URL and loading the first page. Browser Back must continue to work.

For sidebar grouping request updated-date descending order before pagination. Keep missing timestamps last and group them as Unknown date. Merge adjacent groups across page boundaries and retain stable IDs. Apply the same rule to range pages. Counts must describe loaded items unless a total is supplied. Avoid fetching the whole archive for sidebar groups.

The planned preview is a presentation input only. No generated field is available in the current contract. Test conditional rendering with a fixture and omit the line in production until a separately designed source exists.
