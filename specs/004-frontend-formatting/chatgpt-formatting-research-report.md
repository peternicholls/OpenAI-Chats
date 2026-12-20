# ChatGPT formatting research

Research date: 20 December 2026. Scope: branch 004, saved exports and current archive. Implementation and release remain separate decisions.

## Findings

The archive already renders Markdown, tables, code and math. The largest actionable fidelity gap is lost message metadata: the current importer never inserts it, and skips existing message IDs on refresh. The newer custom tags occur in exported text, but their original layout and runtime behaviour cannot be inferred reliably. Preserve their content and order; start with a safe readable representation.

## Evidence and method

The January 26 export contains 1,778 distinct conversation IDs and 63,493 message nodes. All 1,778 IDs occur in the December 19 pre-split-import backup, with the same total message count. This supports the baseline provenance; it does not prove byte identity of every message. The live database contains 2,990 conversations and 137,245 messages. Comparing public conversation and message IDs with the backup gives 1,212 new chats containing 73,364 messages, plus 388 new messages in eight existing chats. No baseline chat or message IDs were removed.

Source locations: the repository folders ending in 2026-01-26-08-54-37-28ec05edc89840ebbb963f264ef55875 (conversations.json) and 2026-12-18-19-31-34-e77adb63991a4033bcee91c7c9eac9be (conversations-*.json and index.html); database paths ~/.chatgpt-archive/chats.db and ~/.chatgpt-archive/backups/chats-before-split-import-20261219-2219.db. The script formatting-inventory.py reads both databases in read-only mode. Pass backup then current path. Counts below match assistant messages by syntax anywhere in stored text, including quoted examples and code; they are not counts of rendered elements. Denominators include all assistant roles regardless of visibility or content type. New-chat cohort excludes additions to existing chats.

| Pattern | January (31,069) | New chats (64,095) |
| --- | ---: | ---: |
| Heading | 6,606 | 4,323 |
| List | 9,345 | 5,283 |
| Table | 1,357 | 2,928 |
| Fenced code | 5,380 | 1,029 |
| Inline code | 5,887 | 2,083 |
| Math delimiters | 1,415 | 244 |
| Markdown HTTP links | 377 | 2,207 |
| Markdown images | 19 | 11 |
| Private use citation prefix | 963 | 1,363 |
| Bracket citation | 88 | 9 |
| File placeholder | 61 | 18 |
| card / grid / caption / Cite opening tags | 0 / 0 / 0 / 0 | 581 / 745 / 1,272 / 1,138 |
| Any opening tag | 1,407 | 2,961 |

Patterns overlap. The new cohort contains 24,506 text, 39,816 thoughts, 8,278 reasoning recap and 764 multimodal messages (all roles). January contains 42,921 text, 6,694 code, 5,176 thoughts, 1,499 recap, 1,004 multimodal and 6,199 other messages (all roles). New messages in existing chats include 260 text, 71 thoughts, 26 recap and 31 multimodal; 12 assistant messages match tables and none match the four named tags. The larger reasoning count reflects this export mix, not a proven model-wide change. Compare rates with care: cohorts have different proportions of processing turns.

## Field and display mapping

| Export evidence | Current behaviour / loss | Recommended display and recovery |
| --- | --- | --- |
| content.parts and content.content_type | Importer joins parts with newlines using str for nonstrings; original part boundaries and object types are lost. | Retain typed parts and their order; Markdown for strings, explicit asset or inspectable fallback for objects. Reimport original JSON for boundaries. |
| Markdown headings, lists, GFM tables and fences | ReactMarkdown with GFM, breaks, Prism; already supports most prose. | Keep semantic elements and copy controls. Check nesting and table alignment, especially across segment boundaries. |
| Math delimiters | Frontend normalises backslash delimiters before remark-math and KaTeX. Preprocessing can also alter code literals. | Protect code spans and fences; render valid math, show source on failure. |
| metadata.content_references, citations | API substitutes matched text with alt or source label; unresolved private use tokens are stripped. New import omits metadata; stored values are empty objects for all 73,752 added messages. | Preserve raw text and metadata; derive safe source links when evidence matches, otherwise show an unavailable marker. Backfill by conversation ID and message node ID. |
| Media pointers, multimodal parts | Filesystem resolution is optional; placeholders and structured payloads may become fallback blocks. String conversion loses pointer structure. | Resolve only verified local assets; provide alt text and missing file state. Original export plus assets needed for repair. |
| thoughts, reasoning_recap, assistant code, tool turns | API clusters processing into a thinking segment; classification may treat code as activity, and ordering uses insertion ID. | Collapsed activity with accessible label; never execute code. Preserve final text and trace parent IDs before proposing branch ordering changes. |
| card, grid, caption | Literal markup is present in text; some survives as visible text and some is consumed by Markdown HTML parsing. | Initially show ordered text with inert unknown markup. Consider a limited responsive layout only after syntax and reference screenshots agree. |
| Cite refs / ref | Literal tag and metadata may coexist; absence of imported metadata prevents dependable resolution. | Match only known IDs to validated source records; otherwise show unresolved reference. Do not invent URLs. |
| Unknown tags and structured payloads | API classifies certain single-line JSON-like payloads outside triple backtick fences; fallback shows text. | Preserve text, label unsupported content, avoid HTML execution and retain surrounding prose. |

### Representative local evidence

* Coordinator sample: conversations-023.json, conversation 6b1a36d9-124c-83ed-b290-252faa8760ef, message 58f84635-7b09-4ac1-889e-f78fd1e2d983. Text contains card with gap, grid with columns and caption; metadata has view_state, content_references, model_slug and parent_id. Database metadata for this message is an empty object. Viewer showed literal card and caption text; no native card layout established.
* OCLP sample: conversations-021.json, conversation 6ae76202-3098-83eb-984c-38b0a3a3890a, message 5246c2e4-642d-4b84-b981-42d922cc5b1d. Cite has refs and ref attributes; metadata includes code_blocks, content_references and search_result_groups. Stored metadata is empty. Exact reference resolution remains unverified.
* HEVY sample: conversation 686b0d70-4e58-8000-9e92-6075f3072550, conversations-009.json. Chrome baseline: conversation 3a18860b-e082-48ea-bfee-6d5b6aee9117, conversations-001.json in December. Both are useful browser comparison routes.

## Browser observations

On 20 December, localhost archive routes for Chrome and HEVY displayed Markdown and code/tables respectively. Chrome had 587 code blocks and no tables in the loaded page; HEVY had 99 tables and 9 code blocks. The coordinator archive route had 209 tables and 91 code blocks, with literal custom tags present in page text, including inside examples. OCLP had 34 tables, 159 code blocks and 103 literal Cite openings in page text. These DOM counts cover loaded pages, not matching messages. The December export viewer was opened with a local subset of two original chunks; its coordinator view showed 34 tables, 12 pre blocks and literal card and caption text in the loaded view. Its pagination and the archive DOM differ, so these totals do not establish a regression. The January ZIP's chat.html opened in a browser as a plain preformatted export viewer; it is not a reference for live ChatGPT styling. No live ChatGPT screenshots or matching interactive runtime were available.

## Export viewer features

The December export includes a standalone viewer in index.html. Opening it and choosing a local export folder displayed conversation search, search within the folder, a language selector, a newest-first conversation list and attachment browsing. The viewer loaded numbered conversation JSON files when given a subset of the export. It warned when the full folder exceeded 1 GB. The January archive instead supplied a chat.html page with preformatted messages and file links.

These features provide useful comparison points for the archive. The viewer's language selector controls its interface. Translation of conversation content was not verified. Attachment browsing was offered in the interface, but complete asset coverage was not verified. The viewer is a separate exported application and its behaviour does not establish which fields the archive imported.

For further inspection, open the December export's index.html locally and select the extracted export folder. The original files remain in the repository's December export directory. Large folders may load slowly. The research used a local subset of the original JSON files for browser comparison.

## Trace and recovery

The importer in chatgpt_archive/importer.py extracts mapping nodes, stringifies parts and inserts content, type, parent and visibility without metadata. Its merge checks existing IDs and only inserts new messages. The schema in db.py has a metadata column, and earlier messages retain populated metadata. The API in archive_service.py orders by database ID, skips empty bootstrap nodes, clusters processing turns, resolves citations and builds segments. formatting_service.py replaces metadata references, splits attachment tokens and structured lines, and appends unplaced attachments. AssistantTurn renders segments through MarkdownRenderer, attachment, thinking or fallback components. MarkdownRenderer strips unresolved tokens and normalises math before parsing.

High confidence: missing metadata in newly imported rows is an importer defect; the raw tags in the original December JSON are source data, not generated by the archive. Medium confidence: some visible tag loss follows Markdown parsing of raw HTML; reproduce with fixtures before changing behaviour. Original interactive state, exact CSS, unavailable remote assets and renderer code cannot be recovered from text alone. The engineering article describes a compiled runtime, not this export schema.

Repair requires original JSON and a backup. Propose a dry run matching both public IDs, reporting missing or conflicting metadata and typed parts, then a separately authorised transactional backfill. Never overwrite nonempty conflicting values silently. Existing baseline metadata may already suffice for citations. Without original export, missing fields cannot be reconstructed from flattened text. Retain canonical text and provenance.

## Documented sources

* [OpenAI Intelligent UI engineering](https://openai.com/index/how-we-built-intelligent-ui/) (18 December 2026): describes Markdown, JSX-like components, JavaScript, compiler and platform renderers. It does not specify local export fields.
* [Export guidance](https://help.openai.com/en/articles/7260999-exporting-your-chatgpt-history-and-data) (accessed 20 December 2026): describes export and viewer; local JSON is the evidence for field shape.
* [Data analysis guidance](https://help.openai.com/en/articles/8437071-data-analysis-with-chatgpt) (accessed 20 December 2026): interactive tables and charts can exist in ChatGPT. Their export reconstruction is unverified.

Open questions: obtain matching live screenshots for card/grid and citation behaviour; inspect chart payload and asset availability; verify source parent traversal and repeated nodes before altering ordering. No evidence establishes a general JSX grammar or faithful interactive reconstruction.
