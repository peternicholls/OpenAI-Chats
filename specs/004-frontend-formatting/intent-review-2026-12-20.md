# Review of the implementation against the requested experience

## Outcome

The implementation delivers useful chart and source preservation work. The completion record covers its chosen scope. It does not establish that the requested conversation experience is complete.

## Findings

### 1. Figures and diagrams remain a visible gap

The [CD Abstraction Layers](http://localhost/conversation/6b256dbe-feac-83eb-9806-4298904457ac) reference shows raw box and text tags and code blocks in place of diagram content. The user image shows an unavailable notice. The [baseline](provenance-visual-baseline-2026-12-20.md) identifies two cards, nested boxes, arrows, captions and three inline SVG diagrams. It also records an exact-ID WebP file at the export root.

The current layout parser supports card, grid and caption wrappers with a restricted grammar. It does not render the nested box, text and icon elements in this example. AppBlock content remains an inert disclosure. The chart component covers the four validated chart types and does not cover these figures.

Define a bounded static figure representation for supported geometry and a safe fallback for expressions. Preserve labels and reading order. Assess template loops from the saved source without executing them. Where a figure cannot be reconstructed, show a clear unavailable state and retain its source for inspection. Compare the actual rendered conversation with the downloaded reference when available.

### 2. Exported images need discovery

The implementation preserves pointers and resolves files already present in the media store. The CD example demonstrates a matching file outside that store. The synthetic image check staged a file in the store and therefore does not establish that an original export import makes the asset available.

Specify safe discovery and import of matching local assets from the selected export, including supported file formats, exact ID matching and missing or ambiguous cases. Verify the CD example after a disposable import with its actual asset source. Review archive size and storage implications before changing import behaviour.

### 3. Viewer improvements were recorded as a separate backlog

The supplied screenshots showed conversation details, model counts, original source links, message pagination and attachment indicators. The plan also recorded language selection and browsing views. The task list placed these in B01–B04 and left them unimplemented. The user expressed interest in these additions and later accepted improvements. Revisit their scope explicitly so the accepted experience is represented in the delivery plan.

Preserve the current entry page, sidebar footer and navigation. Any proposed control must fit the existing shell and retain existing destinations and behaviour. The product menu needs a data inventory before adding Codex, Files, Statistics or Finance views. Prioritise transcript details and pagination using available data. Source links require provenance and access rules.

### 4. Reference evidence has limits

The downloaded viewer omitted the native Chart declaration in the recorded comparison. The archive now draws validated charts from the source data. This verifies a useful reconstruction of values and types. Native visual equivalence and the interactive gallery figures remain unverified. Screenshot coverage of the chart and shell does not establish the appearance of every figure.

### 5. The live database changed during development

The completion record states that two nullable columns were added to the live database during development, with zero populated rows. This exceeds the task list's no-live-database-changes boundary. Preserve the current state and record the schema change. Any data backfill or schema reversal requires a separate decision and backup review.

## Recommended completion criteria

* Keep the existing sidebar, footer and entry page unchanged. Retain the recorded before and after evidence.
* Add a specific CD figure and asset acceptance case. Verify original export import and the displayed result using a disposable database.
* Review chart and diagram appearance against matched reference blocks, recording unsupported elements and the limits of the downloaded viewer.
* Reconcile the accepted viewer controls with the delivery scope and document the outcome for each.
* Reopen F14, F15, F16, F19 and F20 for the outstanding intent review. Preserve existing passing evidence for the work already verified.
