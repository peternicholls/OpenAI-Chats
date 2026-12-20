# Quickstart: Browse Chats by Date

## Prerequisites

- Python 3.11+ for the API backend
- Python environment with the root package and API package installed
- Node.js environment for the Next.js frontend
- An imported archive database at the default path or via `CHATGPT_ARCHIVE_DB`

## Setup

### Backend

```bash
pip install -e .
pip install -e ./api
uvicorn api.main:app --reload
```

### Frontend

```bash
cd web
npm install
NEXT_PUBLIC_API_URL=http://localhost:8000 npm run dev
```

Open the app through the configured nginx entrypoint, or a local reverse proxy that sends `/api/*` to FastAPI and other requests to Next.js. Browser requests use the page's origin; `NEXT_PUBLIC_API_URL` alone does not configure a browser proxy.

## Validation Flow

### 1. Verify the separate date-browsing mode

1. Open the main archive UI.
2. Switch from the normal conversation/search experience into the new date-browsing mode.
3. Confirm that the visible calendar period highlights only days with initiated conversations.
4. Confirm that conversations lacking initiated dates do not appear in dated cells and are reachable through the unknown-date group.
5. If either results request fails, confirm its group shows an error and a retry button instead of an empty state.

### 2. Verify calendar-day detail and adjacent navigation

1. Select a day with known conversations.
2. Confirm that the day-detail list shows conversation summaries and opens the expected conversation.
3. Move to the previous and next calendar period.
4. Confirm that the active range context is preserved while the period updates.

### 3. Verify date-range narrowing

1. Apply a start date only, an end date only, and then both bounds in date mode.
2. Confirm that bounds are inclusive in the viewer's timezone and only dated conversations inside them remain visible/selectable.
3. Confirm the unknown-date group remains accessible and its count is unaffected by the active range.
4. Apply a range and confirm it replaces the day selection and displays grouped results.
5. Submit reversed typed bounds and confirm validation. Pick reversed calendar endpoints and confirm they are reordered and applied.
6. Apply a range with no dated matches and confirm the empty state and clear-range recovery path.

### 4. Verify cross-mode date ordering

1. Open the normal conversation list and sort by initiated date.
2. Confirm that ordering matches `create_time` semantics.
3. Switch to last updated date ordering and confirm that ordering changes to `update_time` semantics.
4. Repeat the same sort validation in the search results page.

## Suggested Test Commands

### Backend

```bash
api/.venv/bin/python -m pytest -q tests/api/test_conversations.py tests/api/test_search.py tests/unit/test_search.py tests/test_cli.py
api/.venv/bin/python -m pytest -q -p tests.api.conftest tests/integration/test_api_conversations.py tests/integration/test_api_search.py
```

### Frontend unit/integration

```bash
cd web
npm exec --yes --package=node@22 -- node node_modules/vitest/vitest.mjs run --coverage
npx tsc --noEmit && npm run build
```

### End-to-end

```bash
cd web
npx playwright test __tests__/e2e/{date-browse,home,search}.spec.ts --reporter=line --workers=1
```

The optional keyword punctuation case requires a fixture database seeded via `tests/dotted_fixture.py`. Run it separately with a fresh fixture API rate-limit window:

```bash
ARCHIVE_FIXTURE_E2E=1 npx playwright test __tests__/e2e/search.spec.ts -g 'full stop through the fixture API' --reporter=line --workers=1
```

## API Smoke Checks

Example calendar summary request:

```bash
curl "http://localhost:8000/api/conversations/calendar?period_unit=month&period_start=2026-05-01&timezone=Europe/London"
```

Example day-detail request:

```bash
curl "http://localhost:8000/api/conversations/by-date?date=2026-05-01&timezone=Europe/London&limit=20&offset=0"
```

Example unknown-date request:

```bash
curl "http://localhost:8000/api/conversations/by-date/unknown?limit=20&offset=0"
```

Example search sort request:

```bash
curl -X POST "http://localhost:8000/api/search" \
  -H "Content-Type: application/json" \
  -d '{"query":"python","sort_by":"updated_date","order":"desc","limit":20,"offset":0}'
```

## Verification: 2026-12-20

- **FR-006, FR-007, FR-010, FR-013, FR-018:** API, library, and browser coverage for one or two inclusive local bounds (including the full 23-hour US spring DST day), selection clearing, reversed/invalid requests, empty-page recovery, and independent unknown-date access. An excluded day returned HTTP 200 with `total: 0`; reversed dates and an invalid timezone returned HTTP 400.
- **FR-008, FR-009, FR-011, FR-014:** Browser coverage for month/week navigation with retained range, opening a paginated day result, restoring its selected day on Back, and returning to the original Search query. The VS Code browser used a built Next.js app and FastAPI on a synthetic archive, not personal export data.
- **FR-015, FR-016, FR-017:** Browser coverage for both sort labels and request changes in the list and Search. API tests verify date ordering before pagination in keyword, semantic, and hybrid modes; ranked-mode tests use synthetic or mocked matches rather than an external embedding service. A real keyword browser check reversed two matching fixture conversations when switching date fields.
- **Python:** 108 focused tests passed. The broader `api/.venv/bin/python -m pytest -q tests --ignore=tests/integration --cov=api --cov=chatgpt_archive --cov-report=term` run passed 470 tests with 76% line coverage, using the existing optional Excel dependency. `api/.venv/bin/python -m pytest -q -p tests.api.conftest api/tests tests/integration` passed 56 legacy/integration tests. CLI smoke commands and arguments are recorded in [Usage](../../docs/USAGE.md#browse-date).
- **Frontend:** 241 Vitest tests passed on Node 22, with 46.21% overall line coverage (no feature-specific minimum specified). `npx tsc --noEmit`, the production build, and focused frontend ESLint passed. The local default Node 26 failed seven existing request/abort-related Vitest cases; the same suite passed on Node 22.
- **Playwright:** 19 tests passed in the standard feature run. The single gated punctuation test passed separately; running it at the end of the full batch exhausted the fixture API's normal rate limit. Existing Ruff findings in the touched Python modules were not increased.

### Performance

Temporary local SQLite fixture: 6,003 conversations, including a dense day with 49 conversations and one unknown-date record. Timings include loopback HTTP and response decoding. Each API route was warmed once, then sampled 20 times. Browser timings include rendering the adjacent calendar heading and may include React Query cache hits.

| Operation | Median | p95 / max | Plan target |
|---|---:|---:|---:|
| Month summary | 10.9 ms | 12.2 / 12.3 ms | <500 ms |
| Day details | 5.2 ms | 6.4 / 7.5 ms | <500 ms |
| Adjacent month API | 7.3 ms | 11.0 / 13.4 ms | — |
| Adjacent month in VS Code browser (five clicks) | 67 ms | max 115 ms | <2 s |

The direct API timing used `America/Los_Angeles` and the May 2026 range, and does not characterize every archive size. One overlapped API benchmark/browser run hit the normal local HTTP rate limit; browser timings were collected after that window cleared. No user study was conducted to measure the two-minute discovery target or archive-wide reachability percentage.

## Refinement acceptance walkthrough

1. Open Browse by date without URL state. Confirm the current month and selection instruction.
2. Select a populated day, browse another month, then use Today. Confirm the original selection remains visible.
3. Select a cross-month range in Select range mode, including an empty boundary. Confirm grouped results, then clear the range.
4. Collapse a day by clicking its heading. Open a chat and use the labelled return button. Confirm the selection, group state and scroll position return.
5. Inspect sidebar groups by updated date and the active highlight. Verify unknown dates, keyboard controls and the stacked mobile layout.
6. Confirm rows omit the third line when no generated preview exists.

7. Open a chat from a later loaded page in each source view. Confirm return restores filters, loaded position and collapsed groups. Test direct links and rejected external return targets.
8. Verify sidebar chats without updated timestamps appear in the final Unknown date group. Check that groups spanning page boundaries remain together.
9. Check the calendar with zero-count days, cross-year ranges, keyboard navigation and non-colour selection indicators. Verify preview absence does not show an excerpt.
