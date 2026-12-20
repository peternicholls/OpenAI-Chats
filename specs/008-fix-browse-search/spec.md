# Feature Specification: Restore All Conversations and Keyword Search with Full Stops

**Feature Branch** `008-browse-search-planning`\
**Created** 2026-12-20\
**Status** Implemented and verified locally\
**Input** The home-page **All** button fails to load conversations. A keyword search for `dot.` fails while `dot` succeeds.

## Clarifications

### Session 2026-12-20

Planning assumptions carried forward from feature 008. No new user decisions were required.

- **All** means every matching row is reachable by scrolling. The bulk checkbox selects only loaded rows.
- A full stop separates indexed words. Matching does not require the actual punctuation. Dotted compounds preserve adjacency. Advanced expressions such as `dot. OR cat` retain their existing syntax rules and are outside the plain-text repair.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Browse all matching conversations (Priority P1)

As an archive reader, I can switch to **All** and scroll through the conversations that match my current filter and sort. I can switch back to **Pages** at any time.

**Why this priority** — The current All view fails as soon as it is opened.

**Independent test** — Open **All** in an archive with over 200 conversations, scroll past two list boundaries to the final row, and switch back to **Pages**.

**Acceptance scenarios**

1. Given a stable set of 205 conversations, when I switch to **All** and scroll to the end, all 205 are reachable once, in the chosen order, including items tied on the primary sort field.
2. Given an active tag, when I change sort direction or navigate to another tag in **All**, the list starts at the top with the new results. When I switch to **Pages**, page one uses the active sort and tag.
3. Given a failed first or later load, when the error appears, I can retry or return to **Pages**. Rows already loaded in **All** remain available if a later load fails.
4. Given that some rows are loaded in **All**, when I use the bulk selection checkbox, it acts on the currently loaded rows and its label identifies that scope. Additional rows stay unselected until I select them.

### User Story 2 - Search plain keywords containing full stops (Priority P1)

As an archive searcher, I can paste ordinary text ending in a full stop or containing a dotted term into keyword search and get results based on the indexed words.

**Why this priority** — A common part of copied text currently causes a syntax error.

**Independent test** — Search a known archive for `dot`, `dot.`, and a dotted term such as `config.json` through the web UI and CLI.

**Acceptance scenarios**

1. Given messages matching `dot` and `alpha beta`, when I search for `dot.` and `alpha. beta.`, I get the same matching conversations as for the corresponding unpunctuated queries.
2. Given a message containing `config.json` and a message containing `config example json`, when I search for `config.json`, the first matches. Words inside the dotted term must be adjacent in that order.
3. Given a query consisting solely of full stops and spaces, when I search, I receive a readable message explaining that it contains no valid terms.
4. Given a quoted phrase, Boolean expression, proximity expression, or prefix query that already works, when I run the same query, its existing meaning is preserved. The keyword portion of hybrid search uses the same full-stop behavior as keyword search.

### Edge Cases

- At the current **All** eligibility threshold of 100 matching conversations or fewer, the ordinary **Pages** view remains available and the toggle follows its existing visibility rule. If a filter change drops the count while already in **All**, **Pages** remains accessible, even for zero results.
- A final batch may be partial or full. A known end of the list stops further requests.
- Switching modes or changing the sort or tag while a load is pending keeps stale rows out of the new list. Already selected conversation IDs keep their existing scope until selection is cleared or cancelled.
- **All** operates on the current archive. If it changes during browsing, reopening or refreshing the view starts a new traversal. Exact counts and order are measured against a stable archive.
- A word that looks like a search operator inside a dotted term, such as `env.OR.example`, is part of that term.
- Full stops are word delimiters for plain keyword search. A search for `config.json` can also match the same adjacent indexed words with a different delimiter. Existing explicit search syntax keeps its current rules.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — **All** MUST offer one scrollable view of every matching conversation, with additional results available through scrolling and no fixed archive-size cutoff. It MUST preserve the current tag filter and requested order, and ties MUST remain stable across loads.
- **FR-002** — **All** MUST reset its scroll position and results on sort or filter change and discard stale loads. Returning to **Pages** MUST restore the first page with the active sort, filter and configured page size.
- **FR-003** — Conversation load failures MUST display readable messages. The **All** user MUST be able to retry the failed load or return to **Pages**. A subsequent load failure MUST preserve previously loaded rows.
- **FR-004** — Bulk selection in **All** MUST clearly apply to currently loaded conversations. New rows MUST stay unselected by default and existing individual selection and export behavior MUST be preserved.
- **FR-005** — Plain keyword queries containing full stops MUST be accepted across web and CLI when searchable terms remain. Sentence-ending full stops MUST preserve the matches of the corresponding plain query. Words separated by full stops within a single term MUST match as an ordered, adjacent sequence. Hybrid keyword matching MUST share these rules.
- **FR-006** — Existing explicit search syntax, filters, result ordering, pagination and semantic-only search MUST retain their behavior. A query containing only full stops and whitespace MUST receive a readable no-valid-terms error in keyword search.

### Key Entities

- **Conversation list** — Conversation summaries for the active tag and ordering, presented as pages or one scrollable view.
- **Keyword query** — User-entered text interpreted as plain keywords or existing explicit search syntax.

### Assumptions and Scope

- Existing archive contents, tag data, search index, and export workflows support the repair.
- All loading errors should display useful text when one is available. Ordinary search pagination and archive import are outside this fix.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — In a 205-conversation fixture with ties across load boundaries, every matching ID is reachable exactly once in **All**, including the final row. The same holds for a tag-filtered fixture with 200 matching rows. A simulated 10,001-row traversal reaches the last ID and makes no further request.
- **SC-002** — Each tested initial and subsequent loading failure shows readable text and permits recovery. A later failure retains all rows loaded before that request.
- **SC-003** — Both web and CLI keyword search return matching conversation IDs for each full-stop example as defined by the acceptance scenarios, return a readable error for full-stop-only input, and retain the results of explicit syntax controls.
