# Implementation Plan: Restore All Conversations and Keyword Search with Full Stops

**Branch** `008-browse-search-planning` | **Date** 2026-12-20 | **Spec** [spec.md](spec.md)

## Summary

Load **All** on demand through the existing conversation endpoint, in batches of up to 100. Reuse the virtualized list and add a stable secondary sort for offset pagination. Normalize FastAPI error details at the client boundary. Prepare dotted plain terms for SQLite FTS5 at the existing keyword query boundary so API, CLI and hybrid keyword matching share the repair.

## Integration approach

This planning branch starts at main `f4e56bc`. It adapts the feature 008 documents from `0d46c03`, which also contains an implementation candidate. Compare that commit against its parent `7126e25` before writing code. Reuse matching changes and fill only verified gaps. Keep unrelated package metadata and earlier agent guidance out of the application change. Do not merge duplicate planning files.

First reproduce the failures on the baseline. Review the candidate against T002–T012, then run T013 and T014 on the proposed integration revision. Record its commit, fixture counts, exact commands, results and any pre-existing failures separately. Approval to implement or deploy is outside this plan.

## Technical Context

**Language/Version**: Python 3.11 in Docker and CI, TypeScript in the web app\
**Primary Dependencies**: FastAPI, Next.js 16, React 19, TanStack Query v5, TanStack Virtual v3\
**Storage**: SQLite with existing FTS5 porter unicode61 index\
**Testing**: pytest, Vitest, Playwright and browser/API checks in an isolated fixture\
**Target Platform**: macOS development, existing Docker deployment\
**Project Type**: Existing Python CLI and API with a web frontend\
**Performance Goals**: Preserve the constitution's sub-500 ms typical-archive full-text search target. Keep list startup to the first batch and the DOM window proportional to the viewport.\
**Constraints**: Existing 100-row API limit, request rate limit, current result schemas and FTS tokenizer. Exact traversal is verified on a stable archive.\
**Scale/Scope**: The earlier feature 008 investigation reported 2,990 conversations. Acceptance uses deterministic multi-batch fixtures and checks the former 10,000 ceiling separately.

## Constitution Check

| Principle | Before research and after design |
| --- | --- |
| I. Data-first architecture and data integrity | Pass. The archive and index schema are untouched. Reads use stable existing IDs. |
| II. CLI-first interface | Pass. Dotted-term support lives in the shared search core and is tested through the CLI. **All** restores a web view over the existing paginated list capability already available to the CLI. |
| III. Fast search and retrieval | Pass at design. Use the existing index and bound parameters, keep all result fields and filters, and verify the 500 ms target during implementation. |
| IV. Format-agnostic export | Pass. Keep the existing export paths and pass the chosen conversation IDs as before. |
| V. Simplicity and composability | Pass. Reuse the existing routes, query cache, virtualizer and search builder. Extra work is limited to page assembly, retry controls, deterministic tie ordering and plain-term handling. |

## Project Structure

### Documentation

- [Specification](spec.md) and [requirements checklist](checklists/requirements.md)
- [Research](research.md), [data model](data-model.md), [API contract](contracts/browse-search.openapi.yaml), and [verification quickstart](quickstart.md)
- [Implementation tasks](tasks.md)

### Source Code

- `chatgpt_archive/db.py` for the tagged and untagged list SQL, `chatgpt_archive/search.py` for keyword normalization.
- `web/src/app/page.tsx`, `web/src/hooks/useConversations.ts`, `web/src/hooks/queryKeys.ts`, `web/src/components/conversations/VirtualizedConversationList.tsx` and `web/src/services/api.ts` for the web view.
- `tests/unit/test_search.py`, `tests/test_cli.py`, `tests/integration/test_api_{conversations,search}.py` and the existing home, query and client tests under `web/__tests__/` for regressions.

## Implementation Design

### All conversations

1. Add the SQLite conversation ID as the final sort key in both list queries, in the requested direction. Preserve the existing primary sort and null placement. Request the same tag, sort and direction across all batches.
2. Keep the normal list query for **Pages**. Use a separate infinite query for **All** under the conversation invalidation namespace. Start at offset zero, pass the query's abort signal through the client, and keep pages ordered by offset. Advance from the last page's returned offset plus item count. Stop at the reported total or on an empty page.
3. Use the virtualizer's visible range to trigger the next batch near the loaded tail. Request at most one batch at a time, render the first batch as soon as it arrives and avoid automatic replay of the loaded batch chain on focus or reconnect. Scope the query and scroll state to the current sort and tag. Re-entering **All** starts at the top with a fresh traversal.
4. Keep **Pages** accessible throughout **All**, including loading, errors, a narrowed tag and selection mode. Retry the first batch or the failed next batch as applicable. Suspend automatic fetching after a terminal batch error until explicit retry. React Query errors for subsequent batches must leave earlier rows visible. The checkbox in **All** applies to loaded rows. Preserve selected IDs and existing export behavior. Reset the paginated offset when switching modes or changing scope.
5. Decode nonempty string `detail`, FastAPI validation arrays with item `msg` and optional field location, and a string `message`. Fall back to a status-based message for empty or unknown shapes. Preserve string errors used by existing callers. Render request errors as text.

### Keyword search

1. Keep the current explicit-syntax path for phrases, prefixes and actual operator expressions. Distinguish operator-shaped words next to full stops, such as in `env.OR.example` or `OR.`, from operators. In the plain-term path apply existing cleaning, trim outer full stops, and drop terms consisting only of full stops. Quote the resulting text of dotted terms to preserve word adjacency and literal operator-shaped words. Separate ordinary terms as before for implicit AND.
2. Use the existing no-valid-terms error if nothing remains. Keep the original request text available for existing previews and result metadata. Continue to bind the prepared text as the SQLite MATCH parameter.
3. Verify web API and CLI keyword search, the keyword leg of hybrid, and a semantic-only control. Preserve the existing error mapping, filters, response pagination and sort behavior. Use the 500 ms constitution target as an implementation gate.

## Complexity Tracking

No constitution exceptions. Separate query cache entries keep paginated and infinite result types distinct. Two SQL tie-break additions support stable reads across batch boundaries.
