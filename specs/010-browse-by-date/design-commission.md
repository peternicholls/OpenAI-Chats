# Design commission — Browse by Date and conversation sidebar

## Commission

Design a refined visual proposal for the existing conversation archive. Preserve the familiar application and its visual character. The calendar should be quick to scan and the chat lists calm, readable and compact.

The deliverable is a design for owner review. Application implementation and generated-preview backend mechanics are outside this commission.

## Authority

1. [Design grilling transcript](design-grilling-transcript.md) records the original answers and question numbers. It takes precedence over interpretations in other documents.
2. The user’s screenshot referenced before Q34 guides spacing and date headings. Its title-only rows do not override the requested two/three-line rows.
3. [Visual research](visuals/README.md) supplies examples to study. The examples do not authorize changes to the brief.
4. [Specification](spec.md) and [QA design](design-qa.md) provide supporting requirements and checks. Flag any conflict for review.

## Design direction

### Calendar and results

Keep the calendar on the left and results on the right where space permits. Start on the current local month with no selected date and a clear instruction in the results column. Keep navigation compact with previous/next icons, separate month and year dropdowns and Today.

Dates remain unboxed. Place a small count badge beneath populated dates only. Extend the existing palette with five subtle activity shades. Colour indicates activity without requiring a scale or legend. Give selection and ranges a distinct, accessible treatment.

The selected date or range is the heading of the right column. Changing the visible month or pressing Today preserves the selection and results. Normal clicks select populated dates. Explicit range mode allows empty boundaries and selection across months or years. Apply after the second click and reorder reversed endpoints. Keep From/To fields with Apply and Clear range. A populated-day click replaces an applied range.

### Conversation lists

Use the spacing and date-heading rhythm of the user’s reference. Show unboxed chat rows with the title and existing time metadata, plus one truncated generated preview on line three when available. Omit the third line otherwise. Do not substitute a raw excerpt for a generated preview.

Group range results by started date, newest day first and latest started chat first within each day. Group sidebar conversations by last updated date and show that grouping time. Give the sidebar the same two/three-line treatment with tighter spacing.

Both lists start expanded. Clicking anywhere on a heading toggles its group, with a subtle chevron and count. Remember expansion during navigation. Use Today, Yesterday, weekday names for the preceding days through day seven, then full dates. Keep Unknown date beneath the calendar with its count. Highlight the active sidebar chat with a subtle accent background.

### Conversation navigation

Open a chat in the current page. Keep its title on the left and place a slender, source-labelled return button below it. Name the originating view, such as Browse by date, Search results or Conversations. Direct links return to Conversations. Restore the source’s filters, selection, loaded position, collapsed groups and scroll.

### Responsive design

Keep the split where there is room. Stack the views on narrow screens with a collapsible calendar. Preserve readable text, keyboard access, focus visibility and a usable route back to the results.

## Design deliverables

- A desktop visual proposal showing the initial calendar, a selected day and a multi-day range.
- A narrow-screen proposal showing the stacked layout and the calendar collapsed.
- Sidebar examples with expanded and collapsed groups, active chat and rows with and without generated previews.
- Conversation header examples showing the destination-labelled return button.
- A review walkthrough covering range selection, month navigation with a retained selection, collapse and return.
- A comparison against the starting visual reference and the transcript, with any proposed deviations identified for owner review.

Use representative sample content. Show the visual differences at realistic text sizes. Preserve the existing typography, theme and controls wherever possible.

## Review and acceptance

Review the rendered proposals at desktop and mobile widths in light and dark modes. Compare them with the reference for spacing, typography, hierarchy and scanning density. Check long titles, a busy month, empty dates, missing previews, unknown dates and keyboard focus.

Walk through [design QA](design-qa.md) against the proposal. Record evidence and gaps by question number. A proposal is ready for owner review when each decision has a visible treatment or an explicitly recorded limitation. Any departure from an agreed choice needs owner review.

## Boundaries

Do not redesign unrelated search, navigation or transcript rendering. Do not introduce decorative cards around individual chats, boxed dates, additional visual themes or new features without an explicit design decision. Preview generation, storage and refresh remain deferred. Existing app behavior and accessibility must be preserved.
