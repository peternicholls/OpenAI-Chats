# Visual research — Browse by Date

Research date 20 December 2026. These captures are reference material for the design discussion. The agreed decisions remain in [the transcript](../design-grilling-transcript.md). No design changes are approved by these examples.

## Captured examples

### 01 — Compact calendar navigation

![shadcn calendar with month and year dropdowns](01-shadcn-calendar-dropdowns.png)

[shadcn/ui Calendar](https://ui.shadcn.com/docs/components/calendar)

The dropdown example combines previous/next arrows with month and year selectors in one compact header. Dates have open space around them and the selected date has a distinct treatment. This supports Q9 and Q27. The example does not show chat counts, which remain part of our design.

### 02 — Range selection

![shadcn range calendar](02-shadcn-range-calendar.png)

[shadcn/ui Range Calendar](https://ui.shadcn.com/docs/components/base/calendar#range-calendar)

The range has a continuous, light background and distinct endpoints. The example displays two months. Our agreed design keeps the existing calendar and supports navigating across months in explicit range mode. Consider the range treatment for Q6, Q10 and Q30–Q32 without adopting the two-month layout.

### 03 — Activity colour

![GitHub contribution activity colours](03-github-activity-colour.png)

[GitHub public contribution graph](https://github.com/torvalds)

GitHub uses several shades of one colour to indicate activity. Its graph uses a legend and square cells. Our Q27–Q29 call for unboxed dates, count badges and five subtle shades from the existing app palette, with no legend required. The colour variation is a reference only.

### 04 — Grouped rows

![React Aria grouped list example](04-react-aria-grouped-list.png)

[React Aria Collections](https://react-aria.adobe.com/collections#sections)

The example separates groups with small headings and keeps items in a simple list. It demonstrates hierarchy, not the desired final styling. Our Q35–Q40 also require whole-heading collapse, counts and the reference screenshot’s spacing. Avoid importing the example’s outer border and row rules automatically.

### 05 — Return link

![GOV.UK inverse back link](05-govuk-dark-back-link.png)

[GOV.UK Back link](https://design-system.service.gov.uk/components/back-link/)

The inverse example uses a small arrow and readable text on a dark background. Our Q17–Q20 place the slender, source-labelled button below the left-aligned chat title. The example’s placement and generic label differ from that decision.

### 06 — List density and preview

![Apple Notes list and detail panes](06-apple-notes-list-detail.png)

[Apple Notes on Mac](https://support.apple.com/guide/notes/view-your-notes-apd8b73d28be/mac)

Apple shows a list with a title, date and short preview alongside a detail pane. It offers a useful reference for scanning multiple lines. The preview is an example of visual hierarchy, not evidence of generated summaries. Our Q3, Q15, Q16 and Q40 require a generated preview only when available and one truncated line.

## Additional research

- [Apple Notes grouping](https://support.apple.com/en-asia/guide/notes/-apd000074a4e/mac) describes grouping by creation or edit recency. This supports keeping the grouping basis explicit for each view.
- [Linear display options](https://linear.app/docs/display-options) describes grouping and ordering separately, with counts beside groups. This is relevant to Q7–Q8 and Q37.
- [GOV.UK date input](https://design-system.service.gov.uk/components/date-input/) is useful for entering a known date. Our Q11 explicitly retains typed bounds alongside calendar selection.

## Capture notes

The PNGs are browser screen captures of publicly accessible examples. They are included for design review with their source attribution. Some screenshots show a component demo or an illustrative product image. They do not establish the behaviour of our application. Reuse the observations when reviewing the design, and preserve the user’s decisions and original spacing reference.
