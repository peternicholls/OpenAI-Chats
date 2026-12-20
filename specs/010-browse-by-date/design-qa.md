# Design acceptance QA — Browse by Date and conversation sidebar

## Purpose

Run this manual acceptance test after Phase 8 is implemented. It verifies the agreed design in the running application. Record results and evidence for each case. Automated tests remain part of the delivery validation.

## Setup

Use a test archive with known conversation titles and timestamps. Include chats on today, yesterday, two through seven days ago and older dates, with multiple chats on one day and empty days between them. Include chats whose started and updated dates differ, missing timestamps, and enough results to cross a page boundary. Include generated-preview test values and missing values when a supported source is available. Preview generation itself is outside this test.

Record the build, browser, viewport, timezone and test archive. Test at desktop and narrow mobile widths. Use keyboard navigation as well as pointer interaction.

## Acceptance cases

| ID | Action | Expected result |
|---|---|---|
| QA01 | Open Browse by date with no saved state. | Current local month appears. No day is selected. The right column says “Select a date with conversations”. |
| QA02 | Inspect busy and empty dates. | Dates are compact and unboxed. Only populated dates have a count badge beneath them. Five subtle shades extend the app palette to indicate activity. Selection remains distinguishable without colour. |
| QA03 | Use previous/next icons and the month/year dropdowns. | Navigation is quick and the visible month changes correctly, including across years. |
| QA04 | Select a populated day, browse to another month, then press Today. | The right heading and chats retain the selected day. Today returns the calendar to the current month without changing selection. |
| QA05 | Attempt to select an empty day in normal mode. | No day results open. Populated dates remain selectable. |
| QA06 | Select a populated day with several chats. | The right heading names the date. Unboxed rows show title and started time, newest first. |
| QA07 | Inspect rows with and without supplied generated previews. | A generated preview occupies one truncated third line when available. Otherwise the third line is absent. No excerpt substitutes for a generated preview. |
| QA08 | Apply From/To bounds, then each single bound. | The range replaces single-day results. Bounds are inclusive in the viewer’s timezone. The right heading identifies the range and the calendar highlights it. |
| QA09 | Enable Select range and choose boundaries across months or years, including an empty day. Choose the earlier boundary second. | The dates are reordered and the range applies immediately on the second click. Typed reversed bounds show validation. |
| QA10 | Inspect a multi-day range and load further pages. | All matching chats appear once, newest day first and latest started first within each day. A group spanning pages remains together. |
| QA11 | Collapse and expand a day by clicking its heading. Navigate away and back. | Groups initially start expanded. The whole heading toggles, with a subtle chevron and count. The previous expansion state is retained during navigation. |
| QA12 | Inspect date headings near the relative-date cutoff. | Today and Yesterday appear where appropriate. Days two through seven days ago use weekday names. Older days use full dates. |
| QA13 | Open Unknown date beneath the calendar while a range is active. | The link shows the unknown count. Undated chats remain accessible independently of the range. |
| QA14 | Click Clear range, then apply a range again and click a populated day. | Clear removes the range. A populated-day click replaces the range with that day. |
| QA15 | Refresh a URL with a selected day or range and a different visible month. | The visible month and selection or range are restored. |
| QA16 | Inspect the sidebar using chats with different started and updated dates. | Groups and row times use last updated date. The date view still uses started date. Sidebar rows have tighter spacing and optional one-line generated previews. The active chat has a subtle accent background. |
| QA17 | Collapse a sidebar group, load more chats and return from a conversation. | Group state persists during navigation. Groups spanning pages stay together. Missing or invalid updated dates appear in the final Unknown date group. |
| QA18 | Open a chat from date browsing, Search and the sidebar. Use the return button each time. | The chat opens in the current page. Title stays left aligned. A slender button below it names the source view. Return restores filters, loaded position, expanded groups and scroll. |
| QA19 | Open a direct chat link. Test browser Back and an unsafe return target. | Direct links offer Conversations. Browser Back remains usable. Unsafe destinations cannot redirect outside the app. |
| QA20 | Resize to mobile and operate controls with the keyboard. | Columns stack when space is limited. The calendar can collapse. Controls and group headings are keyboard operable with visible focus. |

## Visual review

Compare the running lists with the supplied spacing reference. Check that headings separate days clearly, rows stay compact, and there are no individual cards or boxed calendar dates. Review long titles and previews for clipping, readable contrast and clear focus and selection states. Capture desktop and mobile screenshots.

## Result record

For each case record **Pass**, **Fail** or **Blocked**, the observed result and evidence. Record the reason for any blocked case. A missing generated-preview source can be covered with a supplied test fixture and must be identified in the evidence. Record defects and retest failed cases before accepting the design.

| Case | Result | Evidence / defect |
|---|---|---|
| QA01 | Pending | |
| QA02 | Pending | |
| QA03 | Pending | |
| QA04 | Pending | |
| QA05 | Pending | |
| QA06 | Pending | |
| QA07 | Pending | |
| QA08 | Pending | |
| QA09 | Pending | |
| QA10 | Pending | |
| QA11 | Pending | |
| QA12 | Pending | |
| QA13 | Pending | |
| QA14 | Pending | |
| QA15 | Pending | |
| QA16 | Pending | |
| QA17 | Pending | |
| QA18 | Pending | |
| QA19 | Pending | |
| QA20 | Pending | |
