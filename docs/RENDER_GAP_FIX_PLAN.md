# Rendering gap fix plan

## Scope

The review confirmed one link rendering defect. The CD diagrams render locally
as reconstructed figures, with visual equivalence still unverified. The
Budget Expenses App live page displays migration code, but a matching local
turn comparison remains outstanding. The other shortlist entries need live
review before they can be classified.

## 1. Recover and resolve source links

The Guardian response in
[Find Hope for Britain Paper Link](https://chatgpt.com/c/6b249286-8b58-83ed-849d-8a1eac0c966e)
contains a literal Link expression. Its database row has empty metadata and
no source payload. December's conversations-026.json contains search results,
including the article, but the entries lack reference IDs.

* Build a read-only reconciliation report matching conversation and message IDs
  to the export. Check content equality and record provenance and conflicts.
* Design a narrow parser for Link expressions in prose. Protect fenced and
  inline code and writing blocks. Never evaluate expressions.
* Resolve explicit reference IDs when available. Where IDs are absent, only
  resolve when source evidence identifies a unique matching result. Result
  order alone is insufficient. Preserve an unavailable label for ambiguity.
  A source list can expose verified URLs separately when no inline match exists.
* Reuse URL validation and Markdown escaping in formatting_service.py.
  Restrict links to HTTP and HTTPS. Preserve the original text and metadata.
* For legacy rows, prepare a reviewed, backed up, reversible metadata update
  keyed by exact IDs and matching content. Keep conflicting rows for review.
  New imports should retain the source metadata.

Acceptance requires a synthetic fixture for explicit IDs, missing IDs,
ambiguous results, unsafe URLs and code examples. Compare the Guardian turn
with live ChatGPT and confirm the link destination and surrounding text.
If the source cannot establish the mapping, report the remaining limitation.

## 2. Review figures and images

* Compare the CD conversation visually in live ChatGPT and the archive.
  Check figure placement, labels, arrows, reading order and responsive size.
  Record differences in the three reconstructed diagrams.
* Check the user image by opening its local control and comparing with the
  live image. If unavailable, use the existing media recovery inventory to
  locate the exact asset and check its signature and source ID.
* Keep unsupported geometry and missing assets visible through clear
  notices. Preserve source data. Use disposable imports for recovery checks.

Acceptance requires matched screenshots or a recorded visual limitation,
and verified image identity where recovery is possible.

## 3. Expand the sample

Use scripts/shortlist_render_gaps.py with a small limit. Review the live
and local versions of each selected turn. Record the conversation and node
IDs, evidence, source availability and outcome. Keep a private list of
reviewed IDs and choose fresh leads on the next run.

Complete the local comparison for Budget Expenses App. Check one search
reference and one execution output from the remaining shortlist. Determine
whether the live page shows a citation, an output, an activity disclosure
or no separate content. Only add fixes for verified differences.

## 4. Handle confirmed output and processing gaps

For any visible output missing locally, trace its source through the importer,
stored payload, API segments and transcript renderer. Add a typed segment for
the supported output format and preserve its position. Render text safely
and retain unsupported payloads in an inspectable disclosure. Keep internal
processing records in the existing activity view where appropriate.

Acceptance requires matching live turns, synthetic fixtures for each
supported type and checks that hidden or internal nodes do not become
ordinary replies. Avoid executing archived code or HTML.

## Delivery order

Start with the link reconciliation report and parser design. Review figures
and the next sample in parallel with that investigation. Implement only the
confirmed fixes, then compare the affected turns with live ChatGPT again.
Apply any live database backfill only after reviewing the proposed changes
and backup. Record unresolved cases in the sampling report.
