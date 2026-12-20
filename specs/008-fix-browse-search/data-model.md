# Data Model

## Conversation summaries and pages

- An existing conversation summary carries its OpenAI ID, title, creation and update times, message count, model, tags and favorite status. The OpenAI ID identifies the selected item. The internal SQLite ID is an ordering tie-breaker only.
- A conversation page carries `items`, `total`, `offset` and `limit`. Every page in an **All** traversal uses the same sort, order and tag and has a limit of 100.
- The transient **All** state holds ordered pages, the active scope, the next offset when one exists, and the current load or retry status. Sort, direction or tag changes start at the beginning. Pending responses from a previous scope never enter the new scope.
- A later page failure retains the successfully loaded pages. A completed traversal stops when the response is empty or the consumed position reaches the reported total. The selection set contains existing conversation IDs and has its own lifetime.

## Keyword query

- The raw query remains available to callers and existing preview generation. The prepared MATCH expression is transient.
- Plain text is prepared term by term. Outer periods are delimiters. An internal dotted term produces one quoted FTS phrase. Explicit syntax continues through its existing parser path.
- Query results keep their existing conversation ID, metadata, preview, match count and paging envelope.

No persisted entities, migrations, index rebuilds or data backfills are needed.
