# Formatting implementation plan

Based on the [research report](chatgpt-formatting-research-report.md). Each item references an input ID in [formatting-fixtures.json](formatting-fixtures.json). Estimates are engineering days, including focused verification; total 10–16 days, excluding any live UI runtime reconstruction.

## P0 — Preserve evidence (3–5 days)

* **Incremental, citation:** Store message metadata on insert; retain original text and typed parts with a versioned representation. Match public conversation and node IDs on refresh. Produce a dry run with missing, equal and conflicting records. Backfill only missing fields from the original export after review; use a transaction and backup. Repeated import must be idempotent. Preserve legacy records and surface conflicts. Include existing messages with populated metadata, missing source nodes and duplicate IDs in the dry run.
* **Turns, structured:** Capture source order and parent IDs. Current database insertion order is not a guarantee of the selected branch. Compare parent chains and current node before changing traversal. Keep processing data inspectable without running it.
* Update the core schema and importer first, then API models and the segment builder. Keep raw content available for export and copy. Do not mutate canonical content during rendering.

## P1 — Safe display (4–6 days)

### Preserve the existing interface

Formatting changes apply inside the conversation content area. Preserve the existing application shell, sidebar, sidebar footer, navigation, header, theme, spacing and controls. The Settings, Import, Export, Help and Browse by date links must retain their current placement, styling, destinations and behaviour. Preserve the collapsed rail and mobile navigation drawer as well.

Scope any new styles to the new content components. Review shared CSS and layout changes for effects on existing screens. Use the current interface as the visual baseline and compare before and after at desktop and mobile widths in both themes. Record and resolve unintended changes before accepting each formatting increment.

* **Prose, lists, table, code, math, link:** Keep the existing Markdown pipeline. Protect code spans and fences in both API citation processing and frontend normalisation. Preserve nested lists, table alignment and code text. Use semantic headers, visible focus and keyboard accessible copy controls. Show invalid math as source. Restrict link schemes to approved HTTP(S) and safe local routes; reject executable schemes.
* **Layout, mixed, unknown, malformed:** Add a bounded parser only for explicit supported tags outside code. Preserve source offsets, text and order. Treat attributes as data; accept a small literal column count only. Never evaluate expressions, HTML, event handlers or scripts. On mismatched nesting or size limits, show escaped source and continue with subsequent text. Begin with stacked captions and cards; add responsive columns only after screenshot confirmation. Read order must match source order.
* **Citation, cite-tag:** Resolve against matching metadata and validated links only. Label unavailable references instead of silently deleting them. Expose source labels to assistive technology.
* **Media, structured:** Resolve local assets through the existing media service. Show alt text, filename or an unavailable state. Do not automatically fetch arbitrary remote images. Preserve structured payloads in a labelled expandable text view.
* **Turns:** Keep activity collapsed with a descriptive accessible label; final response remains visible. Never execute tool content.

## P2 — Reference comparison (3–5 days)

* Align API segment discriminants, TypeScript types and React components. Include source ranges or equivalent ordering information for mixed content and attachments. Keep a legacy plain text path.
* Compare actual export viewer and archive at narrow and wide widths, light and dark themes. Obtain live ChatGPT screenshots before claiming visual equivalence for custom layouts, citations or charts.
* Use the December export viewer as a reference for conversation search, folder search, language selection and attachment browsing. Compare existing archive capabilities first. Record gaps and prioritise any additions separately from formatting work.
* Record unsupported shapes and conflicts. Charts with complete declarative data may support a separate component later; interactive state, arbitrary runtime code and missing assets remain unavailable.

### What the export viewer contributes

The December `index.html` viewer is a reference for browsing saved data. Its local folder workflow and pagination differ from the archive. Compare matching message IDs and source text when assessing rendering.

| Viewer feature | Current archive | Follow-up |
| --- | --- | --- |
| Conversation search | Search page and sidebar search exist. | Compare finding the same conversation by title and content. Record missing results and navigation differences. |
| Search within selected folder | Archive search operates on imported conversations. | Check whether multiple export folders need separate scope. Specify provenance and filtering if needed. |
| Newest-first list | Sidebar and conversation list support date ordering. | Compare date semantics, ties and pagination using the same IDs. |
| Attachment browsing | Conversation display resolves local media and shows missing files. | Compare asset discovery and ordering. Assess a dedicated attachment browser for files outside a conversation. |
| Language selector | No interface language selector was found in the current frontend. | Record supported viewer languages and estimate interface translation work if prioritised. Do not assume the viewer translates message content. |
| Local folder selection | The archive imports ZIP files into its persistent database. | Retain the import workflow. Investigate folder import only if it provides value beyond ZIP import. |
| Custom cards and citations | The viewer and archive both showed literal custom markup in the sampled content. | Use the original JSON and metadata to design safe rendering. Obtain a matching live screenshot before claiming visual fidelity. |

Keep browsing improvements in a separate backlog from P0 metadata recovery and P1 rendering. For each proposed addition, record the viewer behaviour, the archive result, the user benefit and an acceptance example. The viewer warned about folders over 1 GB in the research sample, so include large exports in any comparison of loading and search.

### Preferred viewer interface

Scope clarification from the maintainer excludes the export viewer landing page. Keep the archive's existing entry page and import workflow. The transcript controls and details below remain candidates for the browsing backlog.

The viewer examples are design references for separately reviewed improvements. They do not authorise redesigning the existing sidebar or footer as part of formatting work. Any proposed change to existing navigation needs its own scope and visual review.

The maintainer supplied screenshots dated 20 December 2026 at 04.36.10 and 04.36.27 as design references. They show the same conversation with the product menu closed and open. Capture these preferences in the browsing backlog.

| Visible feature | Proposed archive behaviour |
| --- | --- |
| Header with language selector and theme control | Retain light and dark themes. Assess interface translations and make the selected language explicit. |
| Product menu for ChatGPT, Codex, Files, Statistics and Finance | Consider a navigation menu for available archive views. Show products and data categories only where imported data supports them. |
| Search and dated conversation list with attachment indicators | Extend the existing sidebar to show dates and attachment presence where known. Keep search and selection usable with large archives. |
| Conversation title and details toggle | Add a collapsible details panel alongside the transcript on wide screens and below or in a drawer on narrow screens. |
| Last updated, product, saved default model, recorded reply models and counts, message count and conversation ID | Show values backed by imported fields. Preserve per-message model metadata and distinguish the saved default from observed reply models. Label unavailable values. |
| Open original file with JSON filename | Record import provenance and provide a local source link when the original file remains available. Limit access to registered source files, account for files inside ZIPs, and handle missing or moved files clearly. Avoid exposing unrelated conversations in a shared source file. |
| Previous, next, page selector and message range | Evaluate transcript pagination with 50 messages per page as the reference. Define whether counts include hidden and processing nodes, and how pages interact with grouped turns and date separators. Preserve order, deep links and access to every visible message. |
| Paperclip beside conversations | Display an indicator only when attachment presence is known. Provide an accessible label. |

The screenshots establish the preferred layout and controls. They provide no evidence that the archive currently stores product, finance or source file data. Confirm those fields and their availability before designing migrations. Keep private screenshots and conversation content out of committed fixtures.

For acceptance, compare the transcript and details panel at desktop and mobile widths, check keyboard navigation and both themes, and verify model counts and source links against a synthetic export.

## Browser comparison checklist

### Chart regression reference

Use [Chart Demonstration](http://localhost/conversation/6b213789-b1e8-83eb-9be3-cb4ea311681c) as the first chart case. The [baseline](provenance-visual-baseline-2026-12-20.md) identifies the original export and matching nodes. Compare the same chart blocks with the downloaded viewer when available.

* Parse the literal JSON in supported Chart declarations without evaluating expressions. Cover bar, line, scatter and pie, multiple series, horizontal layout, axis bounds and uncertainty bands.
* Check values and labels against the original JSON. Confirm chart order, readable legends, accessible data tables and responsive sizing. Record visual differences against the downloaded viewer.
* Treat AppBlock HTML and scripts as inert content. Assess separately whether a specific figure can be reconstructed from declarative data. Keep a readable fallback for unsupported figures.
* Use synthetic fixtures for automated checks. Live reference screenshots and acceptance of chart appearance remain pending.

For each fixture, compare raw input, API segments and visible output; record browser, viewport, theme and screenshot or failure. Use synthetic data for committed evidence.

| Fixture | Check |
| --- | --- |
| prose, lists | Heading hierarchy, line breaks, list nesting and order |
| table | Header associations, alignment, horizontal scroll and keyboard copy |
| code | Language label, inert code and exact copy |
| math | Inline and display placement; malformed math remains readable |
| link | HTTPS navigable; unsafe target cannot navigate |
| citation, cite-tag | Correct source or explicit unresolved state; no invented link |
| media | Local asset or accessible missing state; no unsolicited remote request |
| layout | Caption order, narrow stacking and keyboard reading order |
| unknown, malformed | Escaped readable content; no execution; following text retained |
| mixed | Prose and fenced tag remain in original order |
| structured | Labelled fallback with inspectable text |
| turns | Collapsed activity followed by final response |
| incremental | Same IDs after reimport; metadata restored without duplicates |
| Existing interface | Sidebar sections and footer, link order and destinations, collapsed rail, mobile drawer, header and theme remain visually and functionally consistent with the baseline. |

Compare January baseline Chrome Ext. Development. and HEVY with December additions Coordinator and OCLP. All four cohort memberships were checked against the pre-import backup. Chrome and HEVY are also present in the December export. Use the corresponding source viewer and original JSON, and compare matching message IDs rather than whole-page counts. Include new messages in existing chats and a deliberately conflicting reimport. Record gaps when reference screenshots or assets are absent. Verify canonical content remains unchanged after rendering and repair.

## Acceptance and limits

Review the dry run before any live repair. Accept each proposed display against its fixture and reference evidence. The archive can reproduce text, semantic Markdown and local assets where saved; it can approximate validated layout. Exact native styling, interactive state and lost metadata without the original export cannot be recovered. No production implementation or release is included in this commission.

## Plan verification · 20 December 2026

* Confirmed the four comparison IDs against the January JSON and pre-import backup. Chrome and HEVY occur in January; Coordinator and OCLP do not.
* Confirmed the importer currently reads metadata for visibility but omits it from the message insert. The database already has a metadata column. Decide how to represent typed parts before proposing a schema migration.
* Confirmed the API resolves citations before building segments and the frontend processes math and citation tokens. Both stages need literal code coverage.
* The screenshot controls are design references. Product support, per-message model counts, source provenance and attachment indicators require field availability checks. The plan includes missing source files and pagination of grouped turns.
* The 10–16 day estimate covers P0–P2 only. Viewer navigation, translation, provenance UI and any backfill execution need separate estimates after a data inventory. P0 dry-run review precedes any live database repair.

This was a review of the plan, source code and recorded research. Implementation, browser acceptance and migration safety remain to be verified when the work is built.
