# Research and implementation commission — Figures and diagrams

**Status:** Implemented and [reviewed locally](figure-and-diagram-fidelity-report.md), partial viewer references pending  
**Branch:** `004-frontend-formatting`  
**Owner:** Project maintainer  
**Primary reference:** [Chart Demonstration](http://localhost/conversation/6b213789-b1e8-83eb-9be3-cb4ea311681c)

## Intent

Make figures and diagrams in the archive conversation view match the downloaded ChatGPT export viewer as closely as the saved data permits. Match the actual visual presentation, including geometry, labels, colour, relationships, spacing and placement within the response. A source disclosure or an unavailable notice does not satisfy a supported figure.

Preserve the existing application shell, entry page, sidebar, footer, navigation and theme controls. Work inside the transcript and the backend data paths needed to render it.

## Starting evidence

* The browser review of Chart Demonstration found 10 rendered charts, one rendered SVG figure, 10 occurrences of “Diagram unavailable”, two unsupported application blocks and raw layout markup. Some diagram source appears as code blocks.
* The conceptual figures include a Venn diagram, a two-by-two matrix, a logic model, a causal loop diagram and nested systems. The response also contains process and system diagrams, other figures and interactive galleries.
* [CD Abstraction Layers](http://localhost/conversation/6b256dbe-feac-83eb-9806-4298904457ac) is a second reference for nested cards, arrows, captions and SVG geometry.
* The source conversations are in the December export's `conversations-025.json` and `conversations-026.json`. The [provenance baseline](provenance-visual-baseline-2026-12-20.md) records IDs and earlier observations.
* The downloaded viewer previously omitted a native chart in one sampled passage. That observation does not establish its behaviour for every figure. The [intent review](intent-review-2026-12-20.md) records the remaining gaps.

## Work requested

1. **Establish the visual reference.** Open the downloaded viewer and archive on the same conversation, message and figure. Record source file hashes, node IDs, viewport, theme and matching screenshots. Inspect the original JSON for each figure. Record cases where the viewer omits or cannot display content and distinguish them from archive defects.
2. **Inventory figure formats.** Identify SVG geometry, text, paths, arrows, markers, transforms, ellipses, cards, boxes, grids, rows, captions, icons and bounded repetition syntax. Record the source constructs needed for each example. Assess Mermaid blocks and application blocks separately.
3. **Implement supported figures.** Extend the parser and transcript components to render the evidenced shapes and relationships. Preserve figure order, captions and surrounding prose. Support nested layouts and numeric template patterns where their meaning can be established safely. Preserve accessible labels and responsive sizing.
4. **Handle unsupported content.** Keep arbitrary scripts, external resources and unrestricted expressions inert. Bound input size, nesting and expansion. Give an explicit fallback with inspectable source when reconstruction is impossible. Record the reason for each unsupported figure.
5. **Compare and refine visually.** Review matching screenshots at desktop and mobile widths in light and dark themes. Check labels, alignment, connector direction, clipping, scale, colour contrast and layout. Record differences and revise the renderer where evidence supports the change.
6. **Create regression fixtures.** Use synthetic equivalents of the observed formats. Cover nested diagrams, labels, connectors, valid geometry, unsupported expressions, malformed nesting, mixed Markdown and attachments. Include browser acceptance examples and preserve existing chart behaviour.

## Acceptance

* Every figure in Chart Demonstration has an inventory entry with its source node, position, rendered outcome and reference status.
* Supported figures display as figures within the conversation, with labels, geometry and relationships checked against the downloaded viewer or source evidence. Record any approximation explicitly.
* The Venn diagram, matrix, logic model, causal loop and nested systems examples receive individual visual review. The CD hierarchy and its SVG diagrams receive the same review.
* No supported figure displays raw tags, template syntax or a generic unavailable notice. Unsupported cases retain inspectable source and a recorded reason.
* The existing 10 chart declarations remain readable and accurate. Sidebar, footer and navigation retain their existing appearance and behaviour.
* Deliver a report, synthetic fixtures, implementation changes and a visual comparison record. Record missing references as pending. Do not claim visual equivalence without matching evidence.

## Boundaries

Use local source files and private screenshots for review. Commit only synthetic fixtures and non-sensitive evidence. Keep original message content intact. Any database repair and release decision remain separate. The attachment recovery work is tracked in [issue 8](https://github.com/peternicholls/OpenAI-Chats/issues/8).
