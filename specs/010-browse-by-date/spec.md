# Feature Specification: Browse Chats by Date

**Feature Branch**: `010-browse-by-date`
**Created**: 2026-05-01  
**Status**: Draft  
**Input**: User description: "ive discovered a need that I want added to the search. I need to be able to browse by date, maybe with a calandar style interface, as a way to help narrow down groups of chats that happened around a time frame but i cant find through search words"

## Clarifications

### Session 2026-05-01

- Q: For date browsing, which date should determine where a conversation appears on the calendar? → A: Use the conversation initiated date
- Q: Where should date browsing live in the product? → A: As a separate mode, while other search modes must also support ordering by initiated date or last updated date
- Q: Should the initiated-versus-last-updated choice affect calendar placement itself, or only sorting outside the dedicated date mode? → A: Keep calendar placement on initiated date, but allow both date fields for sorting outside date mode
- Q: Which timezone should define the calendar day boundaries for initiated date and last updated date? → A: Use the viewer's local timezone
- Q: How should date browsing handle conversations that have no usable initiated date? → A: Show them in a separate unknown-date group

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Browse Chats on a Calendar (Priority: P1)

As a user with many conversations, I want to browse chats by day in a separate calendar-style browsing mode so that I can locate discussions that happened around a known date even when I do not remember the words used.

**Why this priority**: This is the core user need. Without a date-based browsing view, users remain blocked when keyword search fails.

**Independent Test**: Can be fully tested by opening the date-browsing view, selecting a day with known conversations, and verifying that the matching chats for that day are shown.

**Acceptance Scenarios**:

1. **Given** the archive contains conversations across multiple dates, **When** the user opens date browsing, **Then** the interface shows a calendar-style view with days that have conversations visibly distinguishable from days that do not based on each conversation's initiated date
2. **Given** a day contains one or more conversations, **When** the user selects that day, **Then** the system shows the conversations from that day with enough summary information to choose one to open
3. **Given** a day contains no conversations, **When** the user views the calendar, **Then** the day is not selectable in normal day mode; it remains available as a range boundary in range mode
4. **Given** the user is in the broader search experience, **When** they switch to date browsing, **Then** the system opens a separate date-browsing mode without requiring a keyword query
5. **Given** some conversations have no usable initiated date, **When** the user opens date browsing, **Then** those conversations are available in a separate unknown-date group rather than being placed on a calendar day

---

### User Story 2 - Narrow to a Time Window (Priority: P2)

As a user who only roughly remembers when a conversation happened, I want to narrow results to a date range so that I can inspect a smaller set of chats from the relevant time period.

**Why this priority**: Many users remember an approximate week or month rather than an exact date. Range narrowing turns date browsing into a practical discovery tool.

**Independent Test**: Can be fully tested by applying a lower bound, upper bound, or both in date mode and verifying that only dated conversations inside the inclusive local-date bounds remain visible or selectable.

**Acceptance Scenarios**:

1. **Given** conversations exist across many months, **When** the user applies a start date, an end date, or both, **Then** only conversations whose initiated local dates fall on or after the start and on or before the end are shown; an omitted bound is unbounded
2. **Given** the user has already selected a day or month, **When** they adjust the date range, **Then** the visible conversation groups update to reflect the new time window and any selected day outside the range is cleared
3. **Given** the chosen range contains no dated conversations, **When** the filter is applied, **Then** the system shows an empty-state message and an easy way to clear or broaden the range
4. **Given** the user applies a date range, **When** conversations have no usable initiated date, **Then** they remain reachable in the separate unknown-date group, which is not narrowed by the range

---

### User Story 3 - Order Other Search Results by Date (Priority: P3)

As a user searching in non-date modes, I want to order results by initiated date or last updated date so that I can review chats chronologically even when I start from another search mode.

**Why this priority**: Date-based ordering should improve discovery outside the dedicated date-browsing mode as well, especially when keyword or other search methods return many results.

**Independent Test**: Can be fully tested by running a non-date search, changing the sort order to initiated date and last updated date, and verifying that results reorder correctly.

**Acceptance Scenarios**:

1. **Given** the user is viewing search results outside the date-browsing mode, **When** they choose sort by initiated date, **Then** results are ordered by conversation start date
2. **Given** the user is viewing search results outside the date-browsing mode, **When** they choose sort by last updated date, **Then** results are ordered by conversation update date
3. **Given** the user changes between the two date sort options, **When** the selection is applied, **Then** the result ordering updates without changing the active search mode

---

### User Story 4 - Move Between Nearby Dates (Priority: P4)

As a user exploring around a remembered timeframe, I want to move quickly across nearby days, weeks, or months so that I can find related conversations that may have happened slightly earlier or later than I recall.

**Why this priority**: Date memory is often approximate. Efficient navigation across adjacent dates reduces friction and makes browsing useful for real-world recall.

**Independent Test**: Can be fully tested by navigating forward and backward across adjacent dates and verifying that the conversation groups change accordingly without losing the user’s current context.

**Acceptance Scenarios**:

1. **Given** the user is viewing one month or week, **When** they move to the previous or next period, **Then** the calendar-style view updates to that adjacent period
2. **Given** the user is reviewing conversations from a selected date, **When** they move to a nearby date with conversations, **Then** the corresponding conversation list is shown without requiring a new keyword search
3. **Given** the user has applied a date range, **When** they navigate within that range, **Then** the system preserves the current range until the user clears or changes it

---

### Edge Cases

- What happens when multiple conversations occur on the same day? → Show all conversations for that day with summaries that help distinguish them
- What happens when a conversation spans midnight or is updated on a different day than it started? → Place it on the calendar by its initiated date using the viewer's local timezone, and allow updated date to affect ordering only outside date mode
- What happens when initiated date and last updated date would produce different sort orders? → Preserve the user-selected date sort rule and label it clearly
- How does the system handle archives with very dense activity on many consecutive days? → Keep the calendar readable while still allowing access to each day’s conversations
- What happens when the user’s selected date range is invalid or reversed? → Reorder calendar-picked endpoints; show validation for reversed typed bounds and reject invalid API ranges. A missing bound is unbounded
- How are date-range endpoints interpreted? → Both supplied local calendar dates are inclusive and use the viewer's IANA timezone
- How does the system handle conversations with missing or incomplete date metadata? → Keep them out of dated calendar cells and show them in a separate unknown-date group to avoid misleading placement

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST allow users to browse conversations by date without entering a keyword query
- **FR-002**: System MUST provide a separate calendar-style browsing mode that organizes conversations by date
- **FR-003**: System MUST visually distinguish dates that contain one or more conversations from dates that do not
- **FR-004**: System MUST allow users to select a specific date and view the conversations associated with that date
- **FR-005**: System MUST show conversation summaries for a selected date, including enough identifying information for the user to choose the correct chat
- **FR-006**: System MUST allow users to narrow dated conversations using an inclusive local-date range with a start date, end date, or both; an omitted bound is unbounded and the separate unknown-date group remains accessible and unaffected
- **FR-007**: System MUST update the visible conversation set when the selected date or date range changes
- **FR-008**: System MUST allow users to navigate to adjacent time periods while browsing by date
- **FR-009**: System MUST preserve the user’s current date-based browsing context until the user changes or clears it
- **FR-010**: System MUST clearly indicate when a selected date or date range contains no conversations
- **FR-011**: System MUST support opening a conversation from the date-browsing results
- **FR-012**: System MUST assign each conversation to a calendar date using the conversation initiated date and present that rule consistently in the browsing experience
- **FR-013**: System MUST place conversations with unavailable or invalid initiated-date information into a separate unknown-date group rather than placing them on an inferred calendar day
- **FR-014**: System MUST allow users to return from date browsing to the broader search or browsing experience without losing orientation
- **FR-015**: System MUST allow users in other search modes to order results by conversation initiated date
- **FR-016**: System MUST allow users in other search modes to order results by conversation last updated date
- **FR-017**: System MUST clearly label which date field is currently being used when ordering results by date
- **FR-018**: System MUST determine initiated-date and last-updated-date day boundaries using the viewer's local timezone

### Key Entities *(include if feature involves data)*

- **Conversation Date**: The conversation initiated date used to place a conversation within the browsing experience
- **Date Range**: A user-selected start and end date used to narrow the visible set of conversations
- **Conversation Summary**: A compact representation of a conversation shown in date-browsing results to help users identify the correct chat
- **Calendar Period**: A visible time grouping, such as a month or week, used to navigate through dates with conversations
- **Date Sort Rule**: The user-selected ordering basis for non-date search results, using either conversation initiated date or conversation last updated date
- **Day Boundary Timezone**: The viewer's local timezone used to determine which calendar day a conversation belongs to
- **Unknown-Date Group**: A separate grouping for conversations that cannot be assigned a reliable initiated date for calendar placement

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Users can identify and open a conversation from a remembered timeframe without using keywords in under 2 minutes
- **SC-002**: At least 90% of conversations with valid date information are reachable through the date-browsing experience
- **SC-003**: Users can move from one time period to an adjacent period and see updated conversation groups in under 2 seconds
- **SC-004**: Users can narrow the visible set of conversations to a selected date range in one continuous flow without restarting their search
- **SC-005**: Users encountering a date or date range with no conversations receive a clear empty state in 100% of tested cases

## Assumptions

- Users already have conversations available in the application and need an additional discovery path beyond keyword search
- Each conversation can be assigned to one primary browsing date using its initiated-date metadata
- The date-browsing experience complements existing search and conversation-opening flows rather than replacing them, and other search modes continue to support their own result ordering
- Users interpret calendar dates and recent activity relative to their own local timezone
- Some conversations may lack enough initiated-date metadata for accurate calendar placement
- Users may remember an approximate timeframe more often than an exact title or phrase

## Design Refinements — 2026-12-20

These requirements refine the existing date-browsing experience and extend the same grouped list presentation to the conversation sidebar. Earlier requirements continue to apply where consistent. The decisions below supersede automatic initial day selection and any requirement to clear a selected day when changing the visible month.

### User Story 5 — Browse compact dated groups (P1)

As a reader, I can scan a compact list beside a fast calendar, collapse individual days, and open a chat with a clear route back to my browsing context.

**Acceptance scenarios**

1. Given the date page opens without saved state, the calendar shows the current local month with no selected day and the right column says “Select a date with conversations”.
2. Given a populated day is selected, the right column identifies the date and shows compact, unboxed chat rows, latest started first. Each row shows the title and existing time metadata on its first two lines and one truncated generated preview on the third line when available. Without a generated preview the third line is omitted.
3. Given a range is applied, the heading identifies the range and all matching chats appear in collapsible day groups, newest day first and latest started first within each day. Clicking a populated day replaces the range with that day. Unknown dates remain accessible through the link beneath the calendar.
4. Given a chat is opened from any list, its title remains left aligned and a slender destination-labelled return button appears below it. Returning restores that source’s state and position. A direct link defaults to “Conversations”. Opening a chat stays in the current page. The button names the source, such as “Browse by date”, “Search results” or “Conversations”.

### User Story 6 — Navigate the compact calendar (P1)

As a reader, I can jump quickly across months and years and select either a day or an inclusive range.

**Acceptance scenarios**

1. Previous and next icon buttons, separate month and year dropdowns and a Today button navigate the calendar. Today moves to the current month without changing the selected day or range.
2. Dates are unboxed and compact. Only populated dates show a small count badge beneath the date. Five subtle shades extending the existing accent palette indicate relative activity. Selection and ranges have distinct highlighting. Colour is supplementary to the visible count and selection semantics.
3. Normal day selection is limited to populated dates. In explicit Select range mode, two dates including empty days can be selected across months or years. The range applies immediately after the second selection and reversed endpoints are reordered.
4. From and To fields support inclusive optional bounds and Apply. Clear range removes the range. The calendar remains visible and highlights the range. Browsing a different month preserves the selection and right-column heading.
5. URL state preserves the visible month and selection or range on refresh. On narrow screens the layout stacks and the calendar can be collapsed.

### User Story 7 — Scan sidebar activity (P2)

As a reader, I can scan recently updated conversations in the sidebar using the same compact grouped presentation.

**Acceptance scenarios**

1. Sidebar groups use last updated local date. Browse by date uses started local date. Rows show the title, grouping time and an optional one-line generated preview, using tighter spacing than the right column.
2. Both lists start with groups expanded. Clicking anywhere on a day heading toggles it, with a subtle chevron and count. Each group’s state is retained during navigation within the view.
3. Group headings use Today, Yesterday, weekday names for the preceding seven days, then full dates. The active sidebar chat has a subtle accent background.
4. The layout remains usable at narrow widths and supports keyboard interaction and visible focus.

### Deferred scope

Generated-preview creation, storage, refresh, cost and backend integration mechanics require a separate design decision. This cycle specifies presentation only. Existing excerpts must not be presented as generated previews.

### Refinement functional requirements

- **FR-019**: Open the current local month without a selection unless restoring saved URL state. Show the selection instruction until a day, range or unknown group is chosen.
- **FR-020**: Show unboxed dates and count badges only for populated days, with five subtle shades of the existing accent palette indicating activity. Provide non-colour selection cues.
- **FR-021**: Provide previous/next icon buttons, separate month and year dropdowns and Today. Navigation changes the visible month while preserving the active selection and results.
- **FR-022**: Allow populated days in normal mode. In explicit range mode accept two boundaries across months or years, including empty days, and reorder them on completion. Apply calendar ranges immediately.
- **FR-023**: Apply inclusive typed bounds using Apply, allowing either bound to be omitted. Reject reversed typed bounds with a clear error. Clear range removes the range; selecting a populated day replaces it.
- **FR-024**: Show the selected date or range above the right-column results. Group range results by local started date, newest first, and order chats within each day by started time descending with stable ties.
- **FR-025**: Show unboxed title and time rows with one truncated generated-preview line only when a generated value is available. Never substitute an excerpt for a generated preview.
- **FR-026**: Provide an Unknown date link and count beneath the calendar, independent of the active range.
- **FR-027**: Start day groups expanded in both views. Clicking the heading toggles expansion with an accessible chevron and count. Retain each group's state during navigation within the view.
- **FR-028**: Group sidebar conversations by last updated local date, newest first, and show the grouping time. Put missing or invalid updated timestamps in a final Unknown date group without inferring a date. Highlight the active chat subtly.
- **FR-029**: Use Today, Yesterday, weekday names for days two through seven days ago, and full dates for older days. Apply the same labels in both views.
- **FR-030**: Keep the chat title left aligned and place a slender destination-labelled return button below it. Restore the originating URL, filters, loaded position, expanded groups and scroll position. Direct links return to Conversations. Accept only safe internal destinations.
- **FR-031**: Preserve visible month and selection or range in the URL on refresh. Stack the calendar and results on narrow screens with a collapsible calendar and keyboard-accessible controls.

### Decision trace from the design discussion

The entries below record the agreed answers in question order. The screenshot supplied before Q34 is a reference for spacing and date headings. Both lists retain the compact two/three-line presentation.

| Question | Agreed behavior |
|---|---|
| Q1 | Keep the existing split layout with a fast calendar and daily chat counts. |
| Q2 | Selecting a day displays that day’s chats in the right column. |
| Q3 | Add a generated preview as a third line. Defer backend mechanics. |
| Q4 | Keep the existing time metadata on line two. |
| Q5 | An applied range overrides single-day results and shows all matching chats grouped by day. |
| Q6 | Keep the calendar visible with the range highlighted. A populated-day click replaces the range. |
| Q7 | Order chats within each day by latest started first. |
| Q8 | Order day groups newest first. |
| Q9 | Provide previous/next month navigation and a month/year picker. |
| Q10 | Use colour for activity and selection, with distinct selection cues. |
| Q11 | Support both From/To fields and calendar range selection. |
| Q12 | Enter explicit Select range mode before choosing two calendar dates. |
| Q13 | Apply a calendar range immediately after the second date. Typed bounds use Apply. |
| Q14 | Keep two columns where space permits, then stack with a collapsible calendar on mobile. |
| Q15 | Omit the third line when no generated preview exists. |
| Q16 | Truncate the generated preview to one line. |
| Q17 | Open chats in the current page and restore browsing position on return. |
| Q18 | Place a slender return button below the left-aligned chat title, in the breadcrumb position. |
| Q19 | Direct links use Conversations as the return destination. |
| Q20 | Name the actual source view on the button, including Search results for search. |
| Q21 | Preserve the calendar month and selection or range in the URL across refresh. |
| Q22 | Keep the selected date and its results when browsing another month. |
| Q23 | Show the selected date or range at the top of the right column. |
| Q24 | Provide Today to return the calendar to the current month. |
| Q25 | Today preserves the existing selection. |
| Q26 | Empty dates are not clickable in normal day mode. |
| Q27 | Put a small count badge beneath each populated date. Keep dates unboxed and the calendar elegant and slightly more compact. |
| Q28 | Extend the existing app palette. |
| Q29 | Use five subtle shades as an activity indication. Users need no matching scale or legend. |
| Q30 | Allow ranges across months and years. |
| Q31 | Automatically reorder reversed calendar endpoints. |
| Q32 | Allow empty days as range boundaries in Select range mode. |
| Q33 | Provide both Clear range and replacement by clicking a populated day. |
| Q34 | Put an Unknown date link and count beneath the calendar. |
| Q35 | Start all day groups expanded in both lists. |
| Q36 | Remember each group’s expanded/collapsed state during navigation within the view. |
| Q37 | Clicking anywhere on the heading toggles the group. Show a subtle chevron and count. |
| Q38 | Use Today, Yesterday, weekday names for the preceding seven days, then full dates. |
| Q39 | Group the left sidebar by last updated date. The calendar uses started date. |
| Q40 | Use compact title, time and optional generated-preview rows in the sidebar too, with tighter spacing. |
| Q41 | Show the timestamp used for grouping in each row. |
| Q42 | Use a clean, subtle accent background for the active sidebar chat. |
