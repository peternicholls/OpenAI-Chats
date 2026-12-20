# ChatGPT formatting tasks

Source: [Implementation plan](chatgpt-formatting-implementation-plan.md), [research](chatgpt-formatting-research-report.md) and [visual baseline](provenance-visual-baseline-2026-12-20.md).

Work in order within each phase unless the dependency is recorded. Mark a task complete only when its evidence is recorded. Keep the existing application shell, sidebar footer, navigation and theme unchanged. Use synthetic fixtures for committed examples.

The baseline records source matches, before screenshots and the downloaded viewer comparison. Keep reference verification separate from implementation acceptance.

## Phase 1 — Establish the reference

- [x] **F01** Record the commit, working tree changes, browser, viewport, theme and running configuration. Capture desktop and mobile views in both themes, including the expanded sidebar footer, collapsed rail and mobile drawer. Store baseline evidence locally without committing private screenshots.
- [x] **F02** Extend the [provenance baseline](provenance-visual-baseline-2026-12-20.md) to include the Chart Demonstration source hash and metadata comparison. Match all five examples by conversation and node ID. Record text equality and typed part limitations.
- [x] **F03** Compare Chart Demonstration with the downloaded export viewer when available. Record matching node and chart block, viewport, theme, visible values and differences. If unavailable, record the blocker and retain the visual comparison as pending. Source JSON can verify values independently.
- [x] **F04** Review the synthetic [fixtures](formatting-fixtures.json). Add representative chart data for bar, line, scatter, pie, multiple series, horizontal layout and uncertainty bands. Include malformed data, excessive sizes, literal code examples and inert AppBlock content. Record expected output and failure behaviour for each.

## Phase 2 — Preserve source evidence

- [x] **F05** Trace the import paths and define a versioned representation for metadata, typed parts, parent IDs and source order. Preserve canonical text and document compatibility with existing rows and the existing metadata column. Define migration and rollback behaviour.
- [x] **F06** Implement preservation for new imports through the shared merge path. Verify round trips for text, structured parts, metadata and attachments with synthetic fixtures. Check CLI and API imports and repeated imports.
- [x] **F07** Implement a read-only reconciliation report matching conversation and node IDs. Classify missing, equal, conflicting and absent source records. Include duplicate IDs and messages added to existing chats. Report counts and identifiers without exposing message bodies.
- [x] **F08** Review the reconciliation report and backup procedure. Implement transactional, idempotent backfill for missing fields only. Exercise rollback, conflicts and repeat import on a disposable database. Live execution remains a separate decision.
- [x] **F09** Review parent chains and current node selection against source order. Record evidence before changing transcript ordering. Preserve access to processing turns and alternate branches. Complete this review before changing traversal.

F08 depends on F07 and its review. No live database changes are part of these tasks. Chart rendering can use synthetic data while source recovery is pending.

## Phase 3 — Render saved content

- [x] **F10** Protect fenced and inline code during API citation handling and frontend math normalisation. Verify exact code copy, nested lists, table alignment and math fallback.
- [x] **F11** Resolve citations using matching metadata and safe URLs. Show an explicit unavailable reference when resolution fails. Verify citations in prose and literal tokens in code.
- [x] **F12** Define chart segments in the API and TypeScript contracts. Validate literal Chart JSON against supported types, series, axes and finite values. Enforce size limits and preserve source order. Reject expressions and unsupported properties safely. Verify mixed prose, code fences and adjacent attachments.
- [x] **F13** Render validated bar, line, scatter and pie charts inside the transcript. Support evidenced layouts and uncertainty bands. Provide accessible labels and a data table. Compare synthetic charts with the source values and verify narrow layouts and both themes.
- [x] **F14** Handle card, grid, caption and Cite tags with a bounded parser outside code. Render supported content in reading order. Show escaped fallbacks for unknown or malformed input.
- [x] **F15** Preserve AppBlock and other unsupported content as inspectable inert text. Assess declarative figures separately. Verify that scripts, event handlers and remote resources cannot run or load automatically.
- [x] **F16** Verify local media resolution, missing file labels and collapsed activity. Preserve surrounding text and attachment order.

F13 depends on the F12 contract. F14 and F15 must preserve unknown content when chart parsing fails. Apply bounds and safe fallbacks before enabling new rendering for imported content.

F12 accepts only the literal JSON object inside the supported declaration. Reject JavaScript expressions, duplicate or unexpected fields, nonfinite values and excessive data. Keep chart syntax inside code fences and inline code literal. Define the fallback for each rejected case.

## Phase 4 — Verify the interface

- [x] **F17** Scope new styles to transcript components. Check shared CSS and layout changes for effects on existing screens.
- [ ] **F18** Compare before and after screenshots at desktop and mobile widths in both themes. Check sidebar footer placement, link order and destinations, collapsed rail, mobile drawer, header and keyboard navigation. Resolve unintended changes before acceptance.
- [x] **F19** Review the five reference conversations and synthetic fixtures. Compare matching messages and chart blocks against source values. Record differences, missing assets and unverified appearance. Track the downloaded viewer comparison under F03.
- [x] **F20** Review the final change set and evidence. Record each task as passed, blocked or deferred with its reason. Resolve regressions or document remaining limitations. Keep database repair and release decisions separate.

## Separate browsing backlog

These items require their own scope before implementation. The existing entry page, sidebar and footer remain in place.

- [ ] **B01** Assess a collapsible conversation details panel using available model, count and ID fields.
- [ ] **B02** Assess transcript pagination, including visible message counts, grouped turns and deep links.
- [ ] **B03** Assess source file links and attachment indicators using recorded provenance and local file availability.
- [ ] **B04** Review search scope, attachment browsing and interface language support against the downloaded viewer. Estimate each accepted improvement separately.

## Completion record

The working tree contains the implementation. Evidence from private conversations and the disposable database is local under `~/.local/share/openai-chats/formatting-004/`. Only synthetic formatting examples are included in the fixtures.

### Source representation and repair

The existing `messages.content` stays canonical for search, export and copy. `messages.metadata` stores the source JSON object and keeps its existing interpretation. The nullable `messages.source_payload` column stores a v1 JSON object with `version`, zero-based `source_order` in the original mapping, and the unflattened `content` object. Content retains the typed parts, null entries and other saved content fields. `messages.parent_id` retains the source mapping parent, including a parent that has no stored message. `conversations.source_current_node` preserves the selected node from the latest imported revision when provided. References to attachment assets remain in the content envelope. The filesystem continues to supply media bytes.

Fresh databases have the two nullable columns. Older databases gain them in the import or explicitly invoked backfill transaction. New imports insert evidence for new nodes. Existing nodes are matched by public conversation and mapping node IDs and remain untouched during reimport. Older readers can ignore the two columns and keep using the existing text and metadata. A failed transaction rolls back both field and schema updates introduced by that transaction. An operator can restore the verified SQLite snapshot if a completed backfill needs to be reversed. Restoring a snapshot also reverts later writes, so coordinate the restore with the archive owner.

Run the dry report with `python -m chatgpt_archive.reconciliation DATABASE EXPORT`. The export may be a supported ZIP or folder. The read-only report counts statuses by field and emits matching public IDs. The five-conversation copy yielded 11,333 equal fields, 6,180 missing fields and 3,044 records outside the supplied source. A separate synthetic dry run covered duplicate IDs, conflicts and new nodes in an existing chat. The backfill backs up SQLite, checks the snapshot and fills eligible missing fields only when canonical message text agrees. It skips ambiguous IDs and populated conflicting fields. Live repair requires a separate decision.

During development, the live-reload API added the two nullable columns before the migration was moved into the import transaction. A read-only check found zero populated rows in both columns on the live database. Backfill and write testing used disposable databases.

### Evidence by task

| Task | Result | Change and evidence |
| --- | --- | --- |
| F01 | Passed | [Provenance baseline](provenance-visual-baseline-2026-12-20.md), `baseline-status.txt`, `baseline-browser.json` and eight baseline screenshots. |
| F02 | Passed | Six selected nodes across five conversations matched the source text. Metadata and source hashes are in the baseline. Sampled nodes each hold one string part. |
| F03 | Passed | Downloaded viewer opened in both themes. The native bar chart was absent between its headings, while the original JSON supplies all four values. The observed viewer difference and remaining native visual limits are in the baseline. |
| F04 | Passed | [Synthetic fixtures](formatting-fixtures.json) cover four chart types, grouped bars, multiple series, horizontal bars, uncertainty bounds, invalid input, code, media and inert applications. |
| F05 | Passed | Version 1 source representation, compatibility and rollback described above. |
| F06 | Passed | `synthetic-api-import.json` records CLI and ZIP API imports with 33 identical preserved nodes, a null part, metadata and an attachment pointer. Both repeat imports added zero nodes. The original media path served the synthetic image after staging the file. |
| F07 | Passed | Dry report and disposable reconciliation tests. `reference-reconciliation.json` contains the source comparison by ID. |
| F08 | Passed | Disposable SQLite tests verified backup readback, refusal to overwrite a conflict, rollback after the repair started, idempotency and reimport. Live repair is deferred. |
| F09 | Passed | Parent chains and current selections for all five conversations are in the baseline. Following only the selected chains would exclude 371 stored alternate-branch nodes. No traversal changes were made. |
| F10 | Passed | Markdown and API tests cover inline and fenced code, nested lists, table alignment and malformed math. The browser check compared the code clipboard to its parsed source block. |
| F11 | Passed | Inline and Cite token tests use exact metadata matches, approved URLs and a visible unavailable label. OCLP contains Cite identifiers without a matching source identifier in the sampled metadata. |
| F12 | Passed | [Response contract](contracts/message-rendering-api.yaml), API validation and TypeScript union. Rejected declarations remain readable in a text disclosure. Limits include 32,768 characters, 200 data rows and eight series. |
| F13 | Passed | The canvas charts and accessible tables matched ten native source blocks and synthetic data. Chart legend, bounds and uncertainty values are derived from validated fields. |
| F14 | Passed | The parser recognises bounded card, grid and caption tags and displays their contents in reading order. Supported wrappers stack in the transcript. Literal code and unknown or malformed tags stay readable. |
| F15 | Passed | AppBlock bodies render in escaped text disclosures. Synthetic and real examples emitted no application script, iframe or image elements. The two gallery applications contain script-driven output, and no separate declarative figure contract was established for them. |
| F16 | Passed | Verified the image route with a local asset, the missing state, collapsed activity and preservation of prose, chart and attachment order. The ZIP import retains asset references. Media bytes resolve when available in the archive media directory. |
| F17 | Passed | Changes are restricted to transcript components and rendering contracts. No shared stylesheet or application-shell source changed. |
| F18 | Chrome passed, VS Code blocked | Before and after Chrome screenshots and matched link labels, order and destinations at both widths and themes. The header crops matched and the visible footer crop difference was confined to the baseline Next.js development indicator. `keyboard-activity.json` records footer tab order and the collapsed activity control. The macOS lock prevents the additional VS Code browser check. |
| F19 | Passed | The source audit compared labels, values, axes and series for all ten chart blocks by node ID. The five reference routes and the synthetic route were checked in Chrome. The synthetic route displayed eight charts, seven rejected-chart disclosures and one local image, with zero remote requests. HEVY displayed nine file-unavailable labels. Coordinator displayed validated captions where supported and exposed remaining unsupported tags as text. Live ChatGPT chart appearance and interactive application figures remain unverified. |
| F20 | Reviewed | TypeScript and the production frontend build passed. All 58 targeted transcript tests and 358 Python tests passed, including the separately configured integration suite. The full frontend run reproduced the same 18 failures as the baseline in sidebar, conversation, favorites and API tests. Release and live repair remain separate decisions. |

## Review points

1. After F01–F04, confirm the source matches and record missing visual references. Continue work on supported rendering where the data is sufficient.
2. After F05–F07, review the representation and dry run before implementing the F08 repair. Any live repair needs a separate decision and a verified backup.
3. After F10–F16, review the API contract, safe fallbacks and source order together. Use a disposable database for import checks.
4. After F17–F20, review visual evidence and remaining gaps. Keep browsing backlog changes outside the formatting change set.

## Follow-up review

The earlier completion record documents the implemented subset. The [intent review](intent-review-2026-12-20.md) identifies gaps in the user experience. Track these follow-up tasks before declaring the full request complete.

- [x] **R01** Verify the CD Abstraction Layers reference and record matching source and browser evidence for cards, nested text, arrows and figures.
- [x] **R02** Specify and render supported static figures and nested layout elements with bounded parsing. Preserve unsupported expressions as readable fallbacks. Compare against R01.
- [x] **R03** Discover the CD image from the selected export using exact asset identifiers. Verify original export import and local display on a disposable database and media store. Handle missing and ambiguous files.
- [x] **R04** Review the screenshot preferences and deliver a scoped plan for conversation details, model counts, source links and pagination. Record data availability and preserve existing sidebar and footer controls.
- [x] **R05** Record which additional viewer features are supported by the actual export and which need separate data or design decisions. Keep the existing entry page.
- [x] **R06** Revisit visual acceptance for charts and figures with matching reference blocks. Record unsupported interactive behaviour and any missing reference screenshots. Review the full request before closing F20.

Live database repair remains a separate decision. Record the schema changes already made during development.

### Follow-up evidence

| Task | Result | Evidence |
| --- | --- | --- |
| R01 | Matched | The [CD reference](provenance-visual-baseline-2026-12-20.md#follow-up-reference--cd-abstraction-layers) matches both archived messages to the original export. The first browser inspection captured raw wrappers, indented content shown as code, and the unavailable image. |
| R02 | Passed | Numeric card gaps, nested boxes and text, arrow icons and captions display in source order. Static SVG geometry uses a bounded allowlist and an isolated image. The CD reply shows nine arrows, one labelled static figure and two expandable source disclosures for template-driven diagrams. Chrome found zero spurious code blocks. |
| R03 | Passed | A clean CLI import from the original extracted export added 2,990 conversations and 111,094 nodes to a disposable database. The CD image resolved from the import and returned HTTP 200 as `image/webp` with the original 52,842 bytes. Chrome decoded it at its saved 708-pixel width. Synthetic ZIP and folder tests exercised exact identifiers, missing assets, ambiguous candidates and repeated import. |
| R04 | Scoped | The [viewer follow-up plan](viewer-follow-up-plan.md) defines data requirements, order, effort and acceptance for details, model counts, pagination, source links and attachment indicators. |
| R05 | Inventoried | The viewer plan records the conversation chunks, manifest, asset mapping, library and separate Codex export. It specifies the decisions required for folder search, Files, Codex, Statistics, Finance and translations. |
| R06 | Compared with limits | Matched CD headings and captions in the downloaded viewer at desktop width in both themes. The viewer exposed raw SVG and template text. Chrome verified the reconstructed conversation at desktop and mobile widths in both themes. The chart API still emits the same ten reference charts. Native ChatGPT figure screenshots and interactive behaviour remain unverified. F18's VS Code check is still outstanding. |

The CD evidence is stored locally with the earlier evidence. `cd-after.json` records the four browser runs and `cd-viewer.json` records the downloaded viewer comparison. The full disposable import used about 258 MiB for image storage on disk. Image discovery considers only referenced raster files from the selected export, with a 16 MiB per-file limit and a 256 MiB copy allowance per import. It tries smaller eligible files first. Reimport skips saved images and can recover additional eligible missing images. Ambiguous export matches remain unresolved. Imported bytes live beside the selected database so the configured read-only media directory can still be used.

F14–F16 and F19 were rechecked with the CD case. F20 now covers the follow-up evidence and viewer plan. The earlier live schema change remains recorded above. The follow-up used disposable databases for import and made no live repair.
