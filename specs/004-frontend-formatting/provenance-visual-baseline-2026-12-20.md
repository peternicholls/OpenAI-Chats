# Provenance and visual baseline

Date: 20 December 2026  
Scope: 004 frontend formatting, current working tree and local archive. Provenance comparisons opened SQLite read-only.

## Provenance

The January source is the extracted 26 January export, `conversations.json`. The December source is the extracted 18 December export. The pre-import backup is `chats-before-split-import-20261219-2219.db` in the archive backup directory.

The following selected assistant nodes were matched by conversation ID and node ID. Equality compares stored content with the source parts joined using the importer's current string conversion. It does not establish preservation of typed parts.

| Conversation | Source | Node ID | Text equal | Metadata keys in source / database | Metadata equal |
| --- | --- | --- | --- | --- | --- |
| Chrome Ext. Development. | January | 977a157d-611a-49ad-9bf3-25ede3ce4ab2 | Yes | 4 / 4 | Yes |
| HEVY chat | January | cce3d26a-38a4-413a-a119-cb58948be568 | Yes | 11 / 11 | Yes |
| Coordinator evidence reconciliation OLD | December, conversations-023.json | 58f84635-7b09-4ac1-889e-f78fd1e2d983 | Yes | 4 / 0 | Missing |
| Running OCLP iMac | December, conversations-021.json | 5246c2e4-642d-4b84-b981-42d922cc5b1d | Yes | 6 / 0 | Missing |
| Chart Demonstration | December, conversations-025.json | 95fa9839-35b1-4b18-bd4a-9d549fc49fc0 | Yes | 4 / 0 | Missing |
| Chart Demonstration | December, conversations-025.json | 13ada212-145d-4a8e-b004-e5f3f45463a1 | Yes | 4 / 0 | Missing |

Each selected node contains a single string part. The neighbouring nodes can contain typed data. The historical text representation alone cannot prove lossless retention of typed parts, null elements or non-part content fields.

Source file SHA-256 values

* January conversations.json — `50de57332c289e1504223c00686f09116a0ac9f8adc5799caa1dc4956408ad65`
* December conversations-023.json — `ba83b56d6230ff5b9ee193c3eface5b6d9e2ae154545b1dbda9581599a2e3ab4`
* December conversations-021.json — `2a8212ad976474fd9533d27bd9a1e7342381a95077989004b86b4c94f55c8898`
* December conversations-025.json — `53894aabe540efd201e120c1c3003b3c0312917fdfe6a97216dbd8d525738af4`

## Browser observations

Baseline commit `143c03d2d1be2df2540a7d1844198a8b3c29587e` plus the initial working tree listed in `baseline-status.txt`. The running development Compose stack used nginx on loopback port 80, FastAPI with reload, and Next.js in development mode. Chrome 159.0.8154.108 captured Chart Demonstration at 1440 × 1000 and 390 × 844, in light and dark themes. The eight captures cover the expanded sidebar and footer, collapsed rail, mobile header and open drawer. Captures and the link manifest are under `~/.local/share/openai-chats/formatting-004/`.

The following transcript observations were recorded in dark mode.

| Conversation | Visible result |
| --- | --- |
| [Chrome](http://localhost/conversation/3a18860b-e082-48ea-bfee-6d5b6aee9117) | Inline code and highlighted code blocks with line numbers and copy controls. |
| [HEVY](http://localhost/conversation/686b0d70-4e58-8000-9e92-6075f3072550) | Lists and emphasis render. Some images appear and some show an unavailable file notice. |
| [Coordinator](http://localhost/conversation/6b1a36d9-124c-83ed-b290-252faa8760ef) | Headings, lists and links render. Caption markup is visible as text. Reasoning indicators appear between replies. |
| [OCLP](http://localhost/conversation/6ae76202-3098-83eb-984c-38b0a3a3890a) | Table and code render. A Cite tag appears as text. |
| [Chart Demonstration](http://localhost/conversation/6b213789-b1e8-83eb-9be3-cb4ea311681c) | Chart definitions appear as literal text. AppBlock HTML also appears as text. The transcript contains headings and explanatory prose. |

## Chart Demonstration

The source is December `conversations-025.json`, conversation `6b213789-b1e8-83eb-9be3-cb4ea311681c`. Two assistant nodes, `95fa9839-35b1-4b18-bd4a-9d549fc49fc0` and `13ada212-145d-4a8e-b004-e5f3f45463a1`, contain chart or application markup. Both flattened texts match the database.

The source contains ten Chart blocks with JSON data that parsed successfully. There are five bar charts, three line charts, one scatter chart and one pie chart. Two AppBlock openings also occur. Their HTML and scripts require separate assessment. Chart declarations include series, data, axes and, for one line chart, uncertainty bounds.

Use this conversation for regression comparisons. Check chart type, labels, values, series, axes, uncertainty bands, order and responsive sizing. Compare matching blocks with the downloaded export viewer when available. Treat AppBlock content as inert until a safe supported representation is specified. Use synthetic data for committed fixtures.

## Downloaded viewer comparison

The December viewer opened over `file://` in headless Chrome 159.0.8154.108 using a private two-chunk folder. The complete export folder did not finish loading within the initial wait. The matching Chart Demonstration title and heading sequence locate the first native bar chart in node `95fa9839-35b1-4b18-bd4a-9d549fc49fc0`, page 1 (messages 1–50 of 101). At 1440 × 1000 in both themes, the viewer displayed the surrounding headings and prose, but omitted the Chart declaration, plot and legend. Pages 2 and 3 showed no native plots either. The first block's series and values are independently confirmed from JSON as Employment rate in percent, A 76, B 58, C 43 and D 29. The viewer did not display those values as chart data. The archive renders these values as bars and an accessible data table. The viewer displayed AppBlock openings as text in the first page. Local screenshots are `viewer-chart-light.png` and `viewer-chart-dark.png`.

Live ChatGPT's native chart appearance, interactive controls and application gallery figures remain unverified. The downloaded viewer establishes the display difference and cannot establish native chart equivalence.

## Parent-chain review

Parent links agreed for all shared stored rows. Mapping iteration order also agreed with insertion order in these five samples, but choosing the selected parent chain would exclude the rows outside it.

| Conversation | Shared rows | On selected chain | Outside selected chain |
| --- | ---: | ---: | ---: |
| Chrome | 833 | 713 | 120 |
| HEVY | 1,534 | 1,463 | 71 |
| Coordinator | 1,002 | 914 | 88 |
| OCLP | 569 | 477 | 92 |
| Chart Demonstration | 439 | 439 | 0 |

Each chain reached its root. The current transcript selection and activity disclosure stay in place. The source choice and each message's position are available for a later traversal design.

## Follow-up reference · CD Abstraction Layers

[CD Abstraction Layers](http://localhost/conversation/6b256dbe-feac-83eb-9806-4298904457ac) is a regression reference for exported diagrams and attachments. The user and assistant nodes, respectively `21883bf3-a38a-4b4a-a6a5-936ca958187d` and `18fc6589-821a-491c-828b-89d19f22ad6d`, match the flattened source in December `conversations-026.json`.

* The assistant response contains two cards with numeric gap syntax, nested box and text elements, arrows, two captions and three inline SVG diagrams. Two diagrams contain four template loops in total. In the archive browser, the surrounding prose and tables render, while tags appear literally and indented layout content appears in code blocks. The current card parser accepts named gap values, and its grammar lacks the box, text and icon elements used here.
* A regression fixture can exercise numeric gaps, nested text, arrows, captions and a static diagram. The first acceptance check is readable hierarchy in source order with inspectable fallback for figures. A separate bounded figure format can represent static geometry. Embedded template loops and expressions must stay inert.
* The user turn retains its image pointer. The browser shows a file-unavailable notice, but an exact-ID WebP image stored as a `.dat` file is present at the extracted export root. The configured media store contains no matching file. This case tests media discovery separately from diagram rendering.
