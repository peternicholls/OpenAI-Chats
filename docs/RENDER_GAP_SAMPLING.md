# Sampling rendering gaps

Generate a private shortlist from the archive:

```sh
python3 scripts/shortlist_render_gaps.py ~/.chatgpt-archive/chats.db --limit 6 \
  --exclude-file ~/.chatgpt-archive/render-gap-review/reviewed-ids.txt
```

The script reads SQLite without changing it. It ranks recent conversations by
signals and rotates between component markup, reference tokens, media, search
and execution. It does not read each conversation as a transcript. Titles and
IDs in its output are private. A signal is a lead, not proof of missing content.

For each selected chat, open its live URL and matching archive path. Compare
the same turn and surrounding content. Record visible differences, source
availability and whether the problem is missing content, incorrect formatting,
an unavailable asset, or an internal processing node that should be suppressed.
If the live page is unavailable, mark the comparison unverified. Do not infer
what the user saw from tool records alone. Stop at the chosen limit; rotate
the sample on later runs by reviewing previously unchecked leads.
For the initial run, omit `--exclude-file`. Record compared conversation IDs
one per line in the private file. Keep turn IDs and evidence in the same
private review directory.

## Comparisons on 20 December 2026

* [Find Hope for Britain Paper Link](https://chatgpt.com/c/6b249286-8b58-83ed-849d-8a1eac0c966e):
  the live Guardian title is a link. The archive displays a literal
  `<Link url={turn498771search0.url.uri}>…</Link>` and a reference unavailable
  label. Check reference metadata before attempting a safe link replacement.
  The local view has image controls; their full visual content was not checked.
* [CD Abstraction Layers](https://chatgpt.com/c/6b256dbe-feac-83eb-9806-4298904457ac):
  the local view now exposes three static diagram figures and the surrounding
  text and tables. Live ChatGPT shows the hierarchy and diagram captions.
  The accessibility snapshots do not establish visual equivalence of figures.
* [Budget Expenses App](https://chatgpt.com/c/67d335dc-9004-8000-8e75-655035fed66d):
  the live page shows formatted migration code. Tool and execution nodes in the
  database are not evidence that a separate visible output is missing. The
  local turn was not compared in this review.

Three shortlist entries were still pending at the end of the initial review.

## Follow-up against the fix plan

| Sample | Comparison and outcome |
| --- | --- |
| Find Hope for Britain Paper Link | The live title links to the Guardian article with a ChatGPT tracking parameter. The export contains the article with the same host and path. The exact conversation and node matched in `conversations-026.json`. Message text and parent matched. Local metadata and source payload were missing. The export has 12 results with no reference IDs, and the link supplies a title expression instead of a literal title. The patched archive shows a reference-unavailable label in place and preserves the surrounding text and original expression. |
| CD Abstraction Layers | The 10-level hierarchy, the small pits-and-lands diagram and the channel-bit diagram appear locally in transcript order. Labels in the hierarchy and its caption match the live accessibility view. The second and third local figures expose Pit, Land and, in the third, channel bits and bit periods. Live accessibility exposed the prose and captions, but did not establish matching arrows, geometry or size for the three figures. Therefore visual equivalence and responsive sizing remain unverified. The local user image opened as a 708 × 1536 WebP. It is byte-identical to the December export asset with the exact pointer from the user turn. Live ChatGPT exposed `IMG_0878.webp`, but its preview was unavailable for visual comparison. |
| Budget Expenses App | The same migration reply shows PHP code blocks and the surrounding Artisan instructions in both browsers. The separate spreadsheet execution nodes do not establish a missing standalone result on this live branch. |
| Ollama memory growth analysis | Live ChatGPT displayed the paragraph without the archived memory marker. The export classifies the reference as hidden. The patched archive suppresses the exact marker in prose, preserves it in literal examples, and displays the matching paragraph. |
| Hypertrophy Dumbbell Routine | The live long-length partials report displays inline source links. The archive has older numbered citation markers and the export carries webpage metadata without matched text, offsets or an identifier joining those markers to URLs. The numbered citation mapping remains unresolved. The archive contains a meal-plan PDF reply and an activity disclosure for its preceding tool output. The local tool row lacks text and a source payload, the December export omits the output node, and the live branch checked did not expose the matching PDF reply. Output fidelity for that turn is unverified. |
| Processor Instructions vs Macros | The assistant turn placing BIOS and EFI above the instruction set appears in both views with the same hierarchy labels and adjoining explanation. The review did not establish geometric equivalence. |

The Guardian destination was verified independently in the live turn and
in the export's search results. The export does not give the renderer an
explicit binding between the link expression and that result.
[Verified Guardian article](https://www.theguardian.com/politics/2026/dec/17/higher-benefits-will-go-to-people-who-have-paid-into-system-under-burnhams-plan)

Use the scoped read-only reconciliation report to review field status and
export member names without printing message bodies.

```sh
python3 -m chatgpt_archive.reconciliation /path/to/chats.db /path/to/export \
  --conversation CONVERSATION_ID --node NODE_ID
```

An exact-node metadata backfill was rehearsed on a disposable import. It
restored only the export's metadata, verified the pre-write backup, and
confirmed that restoring the metadata alone leaves the Guardian reference
unavailable. The live database received no backfill. The review found no
matching live turn that justified a new execution-output segment.
