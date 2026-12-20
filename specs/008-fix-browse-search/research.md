# Research and Decisions

## Baseline evidence

The original diagnosis confirmed the 200/422 list responses and 200/400 keyword responses. The count and quoted-query control below come from the earlier feature 008 research at `0d46c03`.

- `GET /api/conversations?limit=100` returned 200 and reported 2,990 conversations. `limit=10000` returned 422 with a FastAPI validation detail array containing the field and the allowed maximum. The current API client stringifies that array via the Error constructor.
- Keyword `dot` returned 200. `dot.` returned 400. The explicit FTS phrase `"dot."` returned 200. In an in-memory SQLite fixture using the application's tokenizer, unquoted `dot.` produced a syntax error near the period.

## All mode uses bounded requests on demand

**Decision** — Load more conversation summaries from the existing paginated route near the virtualized list's loaded end. Put the stable conversation ID after the user's sort key in the two backing SQL queries.

**Rationale** — The existing route supplies the offset, count and total for the filter. Progressive loading avoids a startup burst, respects the 100-row limit and reduces the chance of hitting the deployment's 100-request-per-minute limit. Offset pagination requires deterministic tie ordering for a stable result set. Keep the API rate limit and surface its message if reached.

**Alternatives considered**

- Raising the server limit would also require changing the shared pagination clamp and could generate much larger payloads and tag lookup batches. It would retain a cutoff.
- Eagerly collecting every batch before showing the list would make startup depend on archive size. Offset pagination over a live archive also cannot guarantee a snapshot across requests.
- A new cursor or streaming endpoint would add an API surface and require broader client and backend changes.

## Plain dotted terms use the existing FTS tokenizer

**Decision** — Trim outer dots and quote terms that contain inner dots after existing plain-term cleaning. Treat dot-only terms as empty. Preserve valid explicit syntax, including proximity and prefix expressions. An operator-shaped word embedded in a dotted compound belongs to that term.

**Rationale** — FastAPI accepts the query and SQLite rejects the unquoted period in MATCH grammar. The application's tokenizer treats periods as delimiters. In a three-row SQLite fixture, `"config.json"` matched `config.json` and `config json`. Searching `config json` as separate terms also matched `config example json`. Quoting the dotted term preserves the intended adjacency. The shared keyword path also serves the CLI and the keyword portion of hybrid search.

**Alternatives considered**

- Deleting every period would turn `config.json` into `configjson`, a different indexed term.
- Splitting every period into independent search terms would lose adjacency inside dotted words.
- Wrapping the entire query in one phrase would alter ordinary multi-term matching and explicit syntax. Changing the tokenizer would require index changes and alter existing tokenization.

## Error formatting belongs in the web API client

**Decision** — Extract string details and messages from the current API error shapes, with an HTTP-status fallback. Existing UI retry actions receive readable Error messages.

**Rationale** — The validation payload is useful as structured JSON and other clients may depend on it. Formatting it for display at the existing client boundary avoids changing FastAPI's response format or duplicating parsing in page components.
