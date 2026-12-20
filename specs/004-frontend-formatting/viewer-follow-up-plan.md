# Viewer follow-up plan

Keep the existing entry page, sidebar, footer and navigation. Add controls within the conversation view first. Use the supplied screenshots as layout references and the extracted December export to establish field availability. Estimates below are engineering days.

| Order | Control | Available evidence | Scope and acceptance | Estimate |
| --- | --- | --- | --- | --- |
| 1 | Conversation details | The conversation response has a public ID, title, creation and update time, default model and stored and visible message counts. | Add a keyboard-accessible details disclosure beside the transcript on wide screens and below the header on narrow screens. Label stored and visible counts separately. Check the public ID and default model against the synthetic import. | 1–2 |
| 2 | Observed reply model counts | The CD reply metadata has both `model_slug` and `resolved_model_slug`. New imports preserve metadata. Legacy rows can have empty metadata. | Report visible assistant replies grouped by recorded resolved model when present, otherwise by recorded reply model. Count missing as unknown. Show the conversation default independently. Verify one fallback, one explicit reply model and one unknown. | 1–2 |
| 3 | Transcript pagination | The current client groups replies and processing messages into turns. Public node IDs can anchor a deep link. | Establish a stable order before adding pagination. Target 50 visible messages per page, widening a boundary to retain a whole turn. Use previous, next, page selector and a range defined over visible messages. Resolve deep links to the page containing the node. Preserve scroll, activity access and the Back destination. | 3–5 |
| 4 | Original source link | The export has 30 numbered conversation chunks and an export manifest. The import does not register which local source file supplied each conversation. | Save provenance per import with a registered export and chunk identifier. Show a source filename and an authorised local action only when available. A conversation-scoped source download must contain only that conversation. Check moved archives, ZIP entries, repeated imports and unregistered paths. | 2–4 |
| 5 | Attachment indicators | Typed parts and the file-name mapping identify references. The library index supplies filenames and IDs. Local presence is a separate property. | Add indicators only for conversations with known references. Distinguish attachment presence from local availability in the details panel. Verify keyboard labels and ambiguous or missing files. | 2–3 |

## Export support and decisions

- **ChatGPT conversations and folder search.** Imported ChatGPT conversations already support archive-wide search, date browsing and sorting. Folder-scoped search needs a durable import source identifier, deduplication rules for conversations found in multiple exports and a filter the user can understand.
- **Files.** The export contains a conversation asset-name mapping and a separate library index. A later Files view can join known identifiers to verified local assets. The import currently discovers referenced raster images. Other file types, library visibility and file lifecycles need their own scope.
- **Codex.** A separate `codex.json` contains records with IDs, titles and turns. The ChatGPT importer does not ingest that schema. A Codex view needs a separate importer and an explicit decision about search and navigation.
- **Statistics.** Conversation and message counts and known models support basic archive statistics. Avoid using these records as a source for cost, token or time-spent estimates without verifying those fields in a dedicated inventory.
- **Finance.** The inspected export does not identify a finance dataset. A Finance view needs a separately identified source and scope.
- **Language selector.** The downloaded viewer localises its controls independently of imported content. Adding archive controls in other languages needs a locale strategy, translated UI strings and format checks, with archived messages preserved verbatim.
- **Entry and product menu.** The current archive entry and existing utility links are the baseline. Only offer a product destination when the archive can serve its data.

Delivery can start with conversation details and reply model counts, followed by pagination. Source links and folder search share the provenance dependency. Dedicated product views and translations require a separate design decision.
