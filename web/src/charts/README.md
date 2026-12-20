# Transcript Charts

Private React components for browsers. The package has no dependency on the archive, Next.js, Tailwind, a database or a remote chart service. Use React and React DOM 18.2 or 19 with a bundler that supports CSS imports. npm installs the Radix and Lucide dependencies.

From the archive's web directory run `npm run pack:charts -- /path/to/output`. In another project install the resulting file with `npm install ./local-transcript-charts-0.1.0.tgz`.

## Example

```tsx
import { Chart, ChartGallery, type ChartData } from "@local/transcript-charts";
import "@local/transcript-charts/charts.css";

const visits: ChartData = {
  chartType: "bar",
  xKey: "month",
  series: [{ dataKey: "visits", label: "Visits" }],
  data: [{ month: "May", visits: 31 }, { month: "June", visits: 46 }]
};

export function Report() {
  return <ChartGallery title="Museum visits" slides={[
    { label: "Visits per month", chart: visits },
    { label: "Trend", chart: { ...visits, chartType: "line" } }
  ]} />;
}

export function Standalone() {
  return <Chart chart={visits} title="Visits per month" />;
}
```

Use `layout: "vertical"` for horizontal bars. Add series for grouped bars or multiple lines. Scatter charts require numeric x values. For a doughnut use `chartType: "pie"`, `nameKey`, `valueKey` and one series with the same value key. Use nonnegative values and a positive sum. Line series may carry `band: {lowerKey, upperKey}`. Bounds inform the axis, tooltip and table. The background stays clear.

Supply validated records with finite numeric measurements. Use a nonempty array, unique series keys, and consistent units. The archive uses up to eight series and 200 rows. The library does not parse JavaScript or run archived applications.

## Image slides and styling

A gallery accepts any number of native or image slides. An image slide has `label`, `src`, optional `filename`, `detail` and `observations`. Use trusted local images or data URLs. Each observation has a text `label`, text `value`, centre `x` and `y`, and hit area `width` and `height`, all coordinates expressed as fractions of the image. The same observations populate the accessible table. For example, a marker in the centre can use `{label:"May",value:"31 visits",x:0.5,y:0.5,width:0.15,height:0.15}`.

Pass `dark` or use a dark class on the document root. The host supplies the standalone plot background. Set --chart-background, --chart-foreground, --chart-muted, --chart-border, --chart-surface and --chart-font at the document root to style menus and cards. The gallery also accepts `initialIndex`, `onChange(index)` and a `note` for image slides.

Use `chartPng(data)` in a browser for a 1800 × 1080 light-background PNG data URL. The lower-level `drawChart(context, data, width, height, dark)` draws to a 2D canvas and returns inspection targets. Use the chart menu to inspect the table or download an image. The included synthetic example is separate from private saved charts.

The optional browser utility `fitDiagramLabels(dataUrl)` measures centred labels against rectangular and circular nodes. Only pass trusted, prevalidated static SVG data URLs. This is a spacing utility, not a sanitiser. It preserves labels that fit, skips transformed and multi-line labels and returns a new data URL when needed.
