# Figure and diagram fidelity review

20 December 2026 · Local development build · [Commission](figure-and-diagram-fidelity-commission.md)

## Findings

The archive rendered 10 native charts, 10 standalone or nested SVG images and nine Mermaid diagrams in Chart Demonstration. The CD response rendered three SVGs in two cards. The simulator and offline city map now render as native transcript widgets. The two gallery applications now have local chart renderers. The mathematical graph and clipboard action remain inert. No import, database repair or release was performed.

The downloaded viewer mixed rendered layouts, source text, placeholders and omissions. No pixel-equivalence claim is possible. The geometry and labels in the saved declarations are the reference when the viewer supplies no picture.

## Reproduction and private evidence

Chrome 159.0.8154.108 opened the December index locally with byte-identical copies of both shards. The local archive used the same conversations via localhost. Captures used light and dark at 1440 × 1000 and 390 × 844, with the archive sidebar expanded at desktop width. Pages were matched by conversation, message text and figure heading. The export viewer paginates and loads content as it scrolls, so a missing visual is recorded only for the sampled passage.

| December file | SHA-256 |
|---|---|
| index.html | fc9bc8f1338d4fb68715914a03a3b72de5be847db7ff5bf556d966620814f915 |
| conversations-025.json | 53894aabe540efd201e120c1c3003b3c0312917fdfe6a97216dbd8d525738af4 |
| conversations-026.json | f415c0860308a3b498734c492ca3bab4b2dbf7182332954226bd2993bd043e24 |

Private evidence is in `~/.local/share/openai-chats/fig004/`. Open `comparison.html` for 100 paired views across four settings. The pairs cover 25 passages, some containing several figures. The gallery includes heading-level comparisons and does not establish a reference for every inner item. The screenshot hashes are in `captures.sha256`. Additional archive captures use suffixes `cardN`, `imgN` and `merN`, starting at zero. The dimension log is `final2.log` and the chart comparison is `chart.log`. The supplementary captures include the later fixed-width doughnut correction and map list. All original content and screenshots stay outside version control.

## Inventory

Chart Demonstration is `6b213789-b1e8-83eb-9be3-cb4ea311681c` in shard 025. Positions below are one-based lines in the original assistant text. The first table belongs to node `95fa9839-35b1-4b18-bd4a-9d549fc49fc0`. A pending reference indicates that a matching rendered version was not established.

| Line | Figure and archive result | Export viewer |
|---|---|---|
| 13 | Vertical bars, canvas and data table | Heading and prose, plot omitted |
| 19 | Horizontal bars | Heading and prose, plot omitted |
| 25 | Grouped bars | Heading and prose, plot omitted |
| 31 | Single line | Heading and prose, plot omitted |
| 37 | Multiple lines | Heading and prose, plot omitted |
| 43 | Scatter | Heading and prose, plot omitted |
| 49 | Pie | Heading and prose, plot omitted |
| 55 | Line and uncertainty bounds | Heading and prose, plot omitted |
| 63 | Gallery A, 22 locally reconstructed examples with captions and previous/next controls | Application markup |
| 209 | Mathematical graph, source disclosure because equation plotting is unsupported | Declaration text |
| 215 | Explorer B, 22 local selectable SVG charts | Application markup |
| 269 | Branching flowchart, local Mermaid | Code |
| 286 | Sequence and participants, local Mermaid | Code |
| 303 | State transitions, local Mermaid | Code |
| 319 | System architecture, local Mermaid | Code |
| 337 | Entity relationships, local Mermaid | Code |
| 350 | Gantt schedule, local Mermaid | Code |
| 371 | Mind map, local Mermaid | Code |
| 398 | Venn, three intersecting circles and seven text labels | SVG source |
| 418 | Matrix, four rectangles and rotated impact axis | Title and SVG source |
| 446 | Logic model, five repeated rows with icons and four downward arrows | Interactive placeholder |
| 466 | Causal loop, four quadratic paths with local arrowheads, signed links and feedback label | SVG source |
| 499 | Nested systems, four offset ellipses with labels | SVG source |
| 519 | Directed acyclic graph, local Mermaid | Code |
| 532 | Timeline, four numbered stages with captions | Numbered layout |
| 561 | KPI grid, four metrics and four repeated threshold-coloured bars | Partial dashboard |
| 606 | Pictogram, 100 rectangles in five rows, 40 highlighted, two legend keys | Template and placeholder |
| 619 | Comparison table, 12 coloured badges | Partial table and labels |
| 632–654 | Local scenario slider, three calculated metrics and an updating SVG comparison | Partial text, SVG and placeholder |
| 679 | Offline regional map, three selectable city markers and the saved addresses | Location list |
| 689 | Two-column capability grid, six icons, headings and captions | Icon grid |

Both applications contain the following ordered examples. The index applies separately to A at line 63 and B at line 215. Each item has the application outcome above. The inline SVG strings in the scripts are output fragments, not independent static declarations.

| Index | Example | Index | Example |
|---|---|---|---|
| 1 | Stacked bars | 12 | Funnel |
| 2 | 100% stacked bars | 13 | Sankey |
| 3 | Area | 14 | Forest |
| 4 | Histogram | 15 | Dumbbell |
| 5 | Box plot | 16 | Slope |
| 6 | Violin | 17 | Bubble |
| 7 | Waterfall | 18 | Lollipop |
| 8 | Heatmap | 19 | Bullet |
| 9 | Radar | 20 | Small multiples |
| 10 | Treemap | 21 | Pareto |
| 11 | Doughnut | 22 | Calendar heatmap |

### Later Chart Demonstration nodes

| Node | Lines and archive outcomes in source order | Viewer reference |
|---|---|---|
| 27d2ce8c-4293-5e41-a546-8bc22684abe2 | 5 specification, paired branches, comparison and output connected by arrows | Branch layout visible |
| 13ada212-145d-4a8e-b004-e5f3f45463a1 | 28 four metric cards, 83 height bars, 95 colour-distance bars, 101 and 109 palette rows, 123–128 badge table, 136 comparison grid with 140 and 151 split bars, 169 Mermaid compiler flow | Review and prose visible, matching individual graphics pending |
| 50897f55-6cc7-50cd-8d62-a4fcbd3965f8 | 5 three-stage flow and output grid, 43 comparison card containing 45 segmented bar and 58 rotated doughnut | Matching rendered card pending |
| e531666f-1508-5d8f-b2b5-de5722fd132f | 5 status grid with badge row, 30–38 status table, 44 architecture and repeated outputs | Partial status and badges, architecture pending |
| 59025a66-0a99-5082-a8e8-40b53184ae17 | 14 clipboard widget retained as source because it invokes an action | Handover passage visible, action pending |
| 4019e674-b35a-523a-a53f-103467903d97 | 7 review metrics and badges, 35–37 and 72–81 status tables, 91 architecture and output grid, 124 five-step list | Review passage visible, individual diagrams pending |
| 6805414d-566a-5e4e-aa72-67bc66fccf2d | 5 four result metrics, 34–36 badge table | Metrics and status labels visible |
| 9ca078cb-c37a-5cd8-a24d-57673a6f402c | One status badge, no figure declaration | Individual reference pending |
| c7db6d10-2490-58b5-906f-0f467cc3fbdc | 5 orchestration SVG with a four-record template, labelled boxes and connecting paths | SVG source |
| 26c2710d-d0e6-5829-9c8d-203a7b100d7a | 17 two result cards, 38–39 badge table, 53 three-output architecture | Results passage visible, individual diagrams pending |

### CD Abstraction Layers

Conversation `6b256dbe-feac-83eb-9806-4298904457ac` in shard 026, node `18fc6589-821a-491c-828b-89d19f22ad6d`.

| Line | Archive | Viewer |
|---|---|---|
| 5 | Ten centred boxes, nine down arrows, descriptions and final caption | Card wrapper and interactive placeholder |
| 28 | Dashed waveform, 38 computed sample stems and points | Inside omitted hierarchy |
| 61 | Stepped filled profile with pit and land labels | Inside omitted hierarchy |
| 90–91 | Profile, 11 guides, three transition markers, nine channel bits and period bracket | SVG and repetition source |

## Visual checks and limits

* In each setting the Venn overlap and matrix axis remained visible. The logic model retained its row order, connector direction and wrapped descriptions. The causal loop runs clockwise. Its paths meet the upper and lower boxes inside their borders as authored. The nested systems retain the saved offsets and translucency.
* Both CD cards preserved the relationship between waveform, profile and labels. The three green transition marks align with the highlighted bits. The waveform endpoint extends one source unit beyond its view box. The source geometry was preserved.
* The static renderer retains explicit fills, uses theme-specific foreground colours and isolates image data from the document. Fonts, spacing, icon glyphs and coloured badges are approximations. The dark navy doughnut segment has lower contrast on dark surfaces. The fixed width of 130 pixels keeps the adjacent count readable. Narrow views offer enlargement for small labels.
* Mermaid layout is computed locally from the source. All nine frames had a rendered SVG, sufficient frame height and no horizontal overflow at normal size in both themes and widths. The first pass exposed clipping and a white dark-mode canvas. The corrected frames measure after drawing, track resizes and choose the active theme. Both conversations had zero main-panel horizontal overflow. No shell code was changed.
* Across the four settings the ten chart tables matched all 54 saved data rows, including units and uncertainty bounds. This is a data check, not a pixel comparison of native plots.
* Layouts are limited to 60,000 characters, 12 levels and 400 nodes. SVG input is limited to 12,000 characters, 32,768 after expansion, 128 elements and eight levels below the root. Repetitions use at most 128 entries. Coordinates use an arithmetic allowlist. Only local validated marker references are accepted. Mermaid input is limited to 4,096 characters and 64 lines, with restricted syntax, a local library and a sandbox without same-origin access. Unsupported input remains inspectable.

## Regression record

Synthetic examples live in `tests/api/test_formatting_service.py`, `web/__tests__/components/MarkdownRenderer.test.tsx` and `web/__tests__/e2e/figures.spec.ts`. The API and reconciliation run passed 192 tests, MarkdownRenderer passed 27, and all four Chrome viewport/theme cases passed. TypeScript passed. The full Vitest run reproduced the same 18 failing test names in the prior private baseline across sidebar, hooks and API-client suites. Those failures remain open.

## Follow-up on the three conceptual diagrams

The later review supersedes the original archive captures for lines 398, 466 and 499. The downloaded viewer again showed the markup in both themes and sizes. The private file `fig004/spacing.html` compares that viewer with the archive before and after, and shows the original geometry at the new size.

Chrome rendered vector SVG data URLs in an image element. The earlier desktop image was 806 pixels wide for a 340-unit view box. CSS preserved aspect ratios throughout. Only the three matched geometry patterns now receive a 560-pixel desktop ceiling and an optional display variant. At 390 pixels the image remained 268 pixels wide. Original geometry restores the saved coordinates at the same display size. The source text stays intact.

* Venn circles keep equal radii. Their upper centres move inward to clear the two central lines of text. The overlap areas consequently differ from the source.
* The causal arrows keep their clockwise direction and end outside the boxes. This removes the collision at the lower label.
* The nested ellipses retain their geometry. The second and third labels move down and the third uses 11 source units instead of 12.

These adjustments are readability choices for these specific templates. There is no rendered export image to establish exact visual equivalence. The expanded API and reconciliation run passed 193 tests.

## Interactive and geographic follow-up

The saved slider starts at 50% and advances in five-point increments. The browser calculates supported people as ten times coverage and positive outcomes as 200 plus three times coverage. At 50% the display shows 500 supported, 350 positive outcomes and 150 additional outcomes. These are hypothetical assumptions. No saved callback runs. The parser recognises this bounded linear template and keeps other expressions as source.

The map uses the saved names and addresses. The export supplied no coordinates or tile data. The regional SVG uses simplified [Natural Earth 1:10m administrative boundaries](https://www.naturalearthdata.com/downloads/10m-cultural-vectors/10m-admin-1-states-provinces/) v5.1.1 and approximate [populated place coordinates](https://www.naturalearthdata.com/downloads/10m-cultural-vectors/10m-populated-places/) v5.1.2. The UK entry for Stoke is matched to Stoke-on-Trent. The regional extent runs from 4.65°W to 0.35°E and from 51.96°N to 54.06°N. The archive makes no map requests. Only the three recognised UK cities are positioned. Other addresses stay in the list.

Private captures in `widgets.html` supersede the earlier section 7 and 8 archive screenshots. The updated API and reconciliation run passed 195 tests.

## Signed-in chart comparison and interaction review

The signed-in ChatGPT.com conversation supplied the ten visual references missing from the December viewer. The built-in browser showed the live charts in dark mode. The live comparison supersedes the earlier statement that no native chart reference was available. The export itself still gave its ten chart widgets zero height, including with search cleared. No downloaded data or live conversation was changed.

The live plots use SVG. The archive uses a responsive canvas with a 432-pixel default height, matched axes, rounded bars, subtle gradients, dashed gridlines, point markers, a stepped interval and a ring with an alphabetical legend. The first three colours are #1f4e94, #3a843f and #ac4f23. The archive retains stronger tick contrast, uses a separate control row when narrow and displays a subset of category ticks when they would collide. It uses a direct local download in place of the live share action. No publishing or sharing occurs.

| Chart | Live reference used for archive |
|---|---|
| Vertical | 0–100%, 25-point ticks |
| Horizontal | 0–80%, 20-point ticks, left category labels |
| Grouped | 0–100%, blue then green |
| Single line | 42–66%, 6-point ticks |
| Multiple lines | 30–90%, 15-point ticks, orange third series |
| Scatter | x 0–12, y 15–75% |
| Pie | Three clockwise ring segments, legend beneath |
| Forecast | 45–81%, stepped lower and upper region |
| Height comparison | 0–1K, 250-unit ticks |
| Colour distance | 0–60, 15-unit ticks |

Hover or use arrow keys to inspect values. Chart options switch between plot and table. The table retains forecast bounds. Native charts download as 1800 × 1080 PNGs on a light background. Static diagrams download as SVGs. Both have an enlarge action. Original geometry and saved SVG source remain available through the diagram menu. The live causal-loop arrow touches the lower label, so the spacing improvements remain the archive default. The subsequent gallery review below supersedes the two application fallbacks. The equation graph is separate.

The chart axis and legend tests passed all 11 cases. The five Chrome tests include keyboard and hover inspection, table switching, enlargement and checking the downloaded PNG dimensions. TypeScript passed. The full frontend suite passed 191 tests and reproduced the 18 previously recorded unrelated failures. Live light-theme matching and pixel equivalence remain unverified.

## Circular systems and shared diagram styling

The current display variant for line 499 replaces the four ellipses with four concentric circles of radii 162, 123, 84 and 41 in a square view box. Two long labels wrap inside their rings. This supersedes the earlier spacing-only variant. The diagram menu still offers the saved elliptical geometry.

The live dark-mode Shared figure specification used a #1b1b1b card, #000000 parallel branches, #303030 outcome and 15% white borders. The corrected archive uses those fills for matching surfaces, with equal-height branch boxes. The logic model uses the same surfaces. The light theme uses corresponding white and neutral fills. Explicit data and palette colours are preserved.

All nine Mermaid diagrams now use the figure card, system type, subdued fills, rounded boxes and themed connectors. The mind map uses four branch colours and a centred hub label. The diagrams support enlargement, PNG download and source inspection. The private gallery `diagram-review.html` compares the earlier and revised renders at both widths in light and dark. Narrow layouts may need enlargement for dense labels. Browser checks measured all 36 frame/viewport combinations and tested exports for the process, sequence, entity, schedule and mind-map diagrams.

## Application block follow-up

A read-only scan of non-hidden archive messages found eight application declarations in four conversations. The two distinct templates each occur four times. The local API returned two gallery segments and zero unsupported application notices in every affected conversation. Original message content is unchanged.

In the signed-in conversation the first application shows a visualisation error. The saved violin expression uses an invalid combination of unary minus and exponentiation. The archive implements the intended Gaussian profiles and identifies that gallery as reconstructed. Its title, descriptions, numeric arrays, palette and navigation derive from the saved application. There is no working live render of that first set to certify.

The replacement runs in nested frames on ChatGPT.com. Its selector chooses a locally drawn inline SVG with a 360 by 215 view box. I selected all 22 choices, compared their names, order and primitive counts, then restored the first choice. For example the first column has width 40 and segment heights 42, 35 and 28, matching the saved literal data. The export includes the drawing logic and data needed for these charts. Neither gallery needs an external data service in the archive.

The archive recognises the reviewed templates using a signature of their structure, with variable labels and bounded numeric tables. It does not execute the saved scripts. Native drawing functions emit allowlisted SVGs for both themes. Unknown applications retain inspectable source. The drawings approximate some typography, strokes and label offsets. A matching shape count is not a pixel match.

The private gallery review is in `application-galleries.html`. All 44 choices decoded at both 1440 and 390 pixels in light and dark without horizontal panel overflow. All six browser tests and 212 Python tests in the API, reconciliation and gallery suites passed. TypeScript passed.

## Follow-up · portable charts and shared layout rules

The live conversation subsequently acquired a third gallery in a later reply. I inspected its 22 working choices. Its main images are embedded WebPs made from a PDF. It is a later visual reference and was never inserted into the older archive records. The two saved galleries use responsive SVGs with local controls, keyboard and pointer inspection and value tables where the templates provide meaningful values. Selected measurement labels and legends have been added. These intentional refinements supersede the earlier exact primitive counts. No numeric flow weights are inferred from the Sankey shapes.

The forecast now has an unshaded line. Its bounds remain in the hover details and data table and continue to inform the scales. This supersedes the earlier stepped fill. The shared React chart components, canvas drawing functions and browser label-fitting utility live in `web/src/charts`. The local package was installed into a separate React project and tested offline. It includes no saved conversations. Private chart data and exports are kept outside the repository.

In Ontology Architecture Convergence, six SVGs and two related layout wrappers now render. A read-only check of indexed-row SVG templates and this conversation passed for 31 SVG occurrences across 17 conversations at the parser level. That count includes copies. It does not imply visual inspection of every conversation. The syntax is limited to literal rows, field and column lookups, safe arithmetic, simple comparisons, bounded label sequences, validated paths and local markers or clips. Unrecognised expressions remain inert.

The browser measures centred labels against surrounding boxes and circles. Short labels retain their sizes. The overflowing dependency label now uses 198 of its box's 220 units. The paired website diagrams stack on small displays. Icon rows use 20px icons, 4px between title and body and 16px clearance from separators. Text-only title cards use 16px padding and stacked cards have 16px gaps. The archive intentionally keeps 14px body text. The private ontology screenshots cover both themes at both widths.

The latest scoped Python run passed 222 tests. Six Chrome tests passed, TypeScript passed and the full frontend suite had 193 passes and the same 18 unrelated failures.

## Processor Instructions vs Macros

In conversation `6b253387-32ec-83ed-8157-37608decf8ce`, all six layout blocks render. The shared parser now recognises themed panels, simple border objects, typed colours, strong dividers, additional static icons and bounded index conditions. The original live comparison uses hosted photos, but the saved AsyncImage declarations only contain image queries. The local comparison retains those descriptions and does not send the queries to outside services.

The live processor comparison left the down arrows aligned to the left. The archive intentionally centres vertical connectors in column layouts. At 1440 and 390 pixels in each theme all 27 down arrows aligned with their column and neighbouring boxes to within one CSS pixel. The private captures are in `processor-review.html`. The wider read-only archive scan returned 683 fewer layout fallbacks. It still identified 2,012 unsupported layout or expression segments, including partial markup. That count is not a count of distinct missing diagrams.

## Email Checker · archived actions

The signed-in conversation uses action cards, column layouts, status icons, an automation reference and a two-choice checklist. The original local response contained six unsupported blocks and an exposed automation declaration. The new response has no fallback segments in this conversation. The automation is an archived reference only. Its ID does not establish live status.

The table starts from saved view state when present. Where an older import omitted that field, a single direct reply matching the exact known action identifiers can supply the selection. Ambiguous replies are ignored. In this conversation the reply and the original export agree with the visible live selection. No database repair was made. Archived action buttons and submission are disabled. The table choices and reset control are local previews with no external effects.

Chrome checks at 1440 × 1000 and 390 × 844 in light and dark recorded no horizontal transcript overflow and no visible raw widget declarations. The fixed-width date boxes retain 8px padding. Private screenshots stay outside the repository.
