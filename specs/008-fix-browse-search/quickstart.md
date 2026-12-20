# Verification Quickstart

Run these checks after implementation using an isolated API and synthetic data. Install Python 3.11 dependencies using the existing CI setup and use the web project's existing test scripts.

## All conversations

1. Seed 205 synthetic conversations with stable IDs and ties across the 100th and 200th rows. Tag 200 of them with one shared tag. Include a second tag with fewer than 100 matches. Use the fixture in `tests/integration/test_api_conversations.py` to establish expected IDs and ordering.
2. Open the home page. **Pages** should use the configured page size. Choose **All** and verify that the first batch can be browsed before later requests complete. Scroll to the end and check the network requests use offsets 0, 100 and 200 with the same sort and tag. Stop at 205 rows. The tagged traversal loads two full batches, stops at 200, and leaves every tagged row reachable once.
3. Change sort, direction and tag while the list is scrolled and again with a delayed response. Confirm the list starts at the top and contains only the current scope. Return to **Pages** and verify it shows page one. Check **Pages** remains available while loading and for scopes below the threshold and at zero results.
4. Use the bulk checkbox when only the first batch has loaded. Verify its label says it applies to loaded rows. Load the next batch and confirm the new rows are unselected. Export a selected subset via the existing UI and check the request carries the selected IDs.
5. Use Playwright route interception to fail the first batch and then, in a separate run, a later batch. Cover structured 422 and string 429 details. Confirm useful text, an operational retry at the same offset, continued access to **Pages**, and retention of loaded rows after a later failure. In the query tests, simulate 10,001 items. Assert 101 sequential requests at offsets 0 through 10,000 in steps of 100, exactly 10,001 distinct IDs in order and no request after the final single row.
6. Toggle a favorite after scrolling through multiple batches. Confirm the saved state appears without repeating list requests or moving the scroll position. Simulate a failed save and confirm the star returns to its previous state, an error appears, and the loaded rows stay in place.

## Keyword search

The browser, API and CLI share the expected IDs and messages in `tests/fixtures/dotted.json`. The home browser tests intercept list responses. The search browser test needs an isolated server. From the repository root with the test dependencies available, use a fresh temporary directory and keep the server running for the browser checks.

```bash
export ARCHIVE_FIXTURE_DB="$(mktemp -d)/fixture.db"
export CHATGPT_ARCHIVE_DB="$ARCHIVE_FIXTURE_DB"
python -c 'from tests.dotted_fixture import seed_keywords; from chatgpt_archive.db import get_db_path; seed_keywords(get_db_path())'
CORS_ORIGINS='["http://localhost:3030"]' python -m uvicorn api.main:app --host 127.0.0.1 --port 8000
```

- Compare result IDs for `dot` and `dot.`, and for `alpha beta` and `alpha. beta.`. For `config.json`, expect only rows with the adjacent words `config` and `json` in that order. Check a dotted term with an operator-shaped segment and a separate stray dot such as `dot .`.
- Run the same fixtures through the keyword API and CLI. In the browser, submit each pair and compound above through normal keyword search. Compare conversation IDs from the result links with the fixture expectations, including the nonadjacent negative control. Check the known title for `dot.`. Repeat the explicit syntax controls below in the browser and CLI. Query `...` and verify a readable message through the UI and CLI, HTTP 400 from the API, and a nonzero CLI exit.
- Compare existing phrase, Boolean, proximity and prefix behavior, including Boolean grouping, with baseline results. Verify date-filtered and sorted pages still follow the existing contract. Test the hybrid keyword leg with supplied deterministic semantic results and check that semantic-only mode receives the raw query.
- To query the isolated API and fixture database directly, set `ARCHIVE_FIXTURE_DB` to the fixture path and run:

  ```bash
  curl -sS http://localhost:8000/api/search \
    -H 'Content-Type: application/json' \
    -d '{"query":"dot.","search_type":"keyword","limit":20}'
  chatgpt-archive --db "$ARCHIVE_FIXTURE_DB" --json search 'dot.'
  ```

## Focused commands

From the repository root:

```bash
python -m pytest tests/unit/test_search.py tests/test_cli.py tests/integration/test_api_conversations.py tests/integration/test_api_search.py
```

From `web/`, use Node 20 to match CI. Run the fixture-backed browser tests with the isolated API on port 8000 and CORS allowing `http://localhost:3030`. If the default Next.js development server cannot resolve Tailwind, start it in a separate terminal with `NEXT_PUBLIC_API_URL=http://localhost:8000 npm run dev -- --webpack -p 3030`. Playwright reuses that server.

```bash
npm test -- __tests__/hooks/useConversations.test.ts __tests__/services/api.test.ts
npm run lint
ARCHIVE_FIXTURE_E2E=1 NEXT_PUBLIC_API_URL=http://localhost:8000 npm run test:e2e -- \
  __tests__/e2e/home.spec.ts __tests__/e2e/search.spec.ts --grep 'All conversations|fixture API'
```

## Performance checks

Reuse the prior project benchmark shape of 2,000 synthetic conversations with 32 messages each. Include common and rare dotted terms and a missing dotted term. On a single open SQLite connection with limit 20, capture three warm-ups and 20 measured library search runs per query, using a monotonic clock. Record the machine and SQLite version. Require nearest-rank p95 below 500 ms for each query and verify result IDs. In the browser verify that the first **All** batch renders with subsequent batches delayed and that the mounted rows remain limited to the visible range and overscan.
