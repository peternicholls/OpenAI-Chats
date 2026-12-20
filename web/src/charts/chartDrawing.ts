import type { ChartData } from "./types";

const palette = ["#1f4e94", "#3a843f", "#ac4f23", "#85549b", "#b14470", "#8d7317", "#4860ae", "#895d39"];
export const color = (index: number) => palette[index % palette.length];

export function chartLegend(chart: ChartData) {
    return chart.chartType === "pie"
        ? chart.data
              .map((row, index) => ({ label: String(row[chart.nameKey!]), index }))
              .sort((a, b) => a.label.localeCompare(b.label))
        : chart.series.map((s, index) => ({ label: s.label ?? s.dataKey, index }));
}

// Prefer five ticks, including both endpoints. Preserve explicit bounds.
export function chartDomain(values: number[], bar: boolean, min?: number | null, max?: number | null) {
    const low = min ?? Math.min(...values, ...(bar ? [0] : []));
    const high = max ?? Math.max(...values, ...(bar ? [0] : []));
    if (low === high) return [low - 1, high + 1];
    const raw = (high - low) / (bar ? 4 : 3);
    const unit = 10 ** Math.floor(Math.log10(raw));
    if (min == null && max == null && unit > 0 && Number.isFinite(unit)) {
        for (const factor of [1, 1.5, 2, 2.5, 3, 4, 5, 6, 7, 8, 9, 10, 15, 20]) {
            const step = factor * unit;
            if (step < raw) continue;
            const bottom = Math.floor(low / step - (bar ? 0 : 0.05)) * step;
            if (Number.isFinite(bottom + 4 * step) && bottom + 4 * step >= high + (bar ? 0 : step * 0.15))
                return [bottom, bottom + 4 * step];
        }
    }
    return [low, high];
}

function ratio(v: number, min: number, max: number) {
    const unit = Math.max(Math.abs(min), Math.abs(max)) || 1;
    const span = max / unit - min / unit;
    return span === 0 ? 0.5 : Math.max(0, Math.min(1, (v / unit - min / unit) / span));
}

function tick(v: number) {
    return Math.abs(v) >= 1000
        ? new Intl.NumberFormat("en", { notation: "compact", maximumSignificantDigits: 4 }).format(v)
        : String(Number(v.toPrecision(5)));
}

export type Hit = { index: number; x: number; y: number; distance: (x: number, y: number) => number };

export function drawChart(
    ctx: CanvasRenderingContext2D,
    chart: ChartData,
    w: number,
    h: number,
    dark: boolean,
    exporting = false,
    soft = false,
): Hit[] {
    const hits: Hit[] = [];
    const ink = soft ? "#625f59" : dark ? "#c3c7ce" : "#52565c";
    const grid = dark ? "#ffffff20" : "#00000018";
    const surface = soft ? "#f4f3f0" : dark ? "#141518" : "#ffffff";
    const font = w < 450 ? 12 : 14;
    const pie = chart.chartType === "pie";
    const horizontal = chart.layout === "vertical";
    const bar = chart.chartType === "bar";
    const scatter = chart.chartType === "scatter";
    const category = chart.nameKey ?? chart.xKey!;
    const labels = chart.data.map((r) => String(r[category]));
    ctx.font = font + "px system-ui";
    ctx.textBaseline = "middle";
    ctx.textAlign = "left";
    ctx.fillStyle = ink;
    function dot(x: number, y: number, r: number, fill: string) {
        ctx.beginPath();
        ctx.arc(x, y, r, 0, Math.PI * 2);
        ctx.fillStyle = fill;
        ctx.fill();
    }
    const legend = chartLegend(chart);
    let top = 12,
        bottom = h - 36;
    if (legend.length > 1 || exporting) {
        const lines: { label: string; index: number; size: number }[][] = [[]];
        let used = 0;
        for (const item of legend) {
            const size = Math.min(w - 4, ctx.measureText(item.label).width + 36);
            if (used + size > w) {
                lines.push([]);
                used = 0;
            }
            lines[lines.length - 1].push({ ...item, size });
            used += size;
        }
        const space = Math.min(lines.length * 25, h * 0.32);
        lines.slice(0, Math.floor(space / 25)).forEach((line, i) => {
            const y = (pie ? h - space : 0) + i * 25 + 13;
            let x = (w - line.reduce((s, v) => s + v.size, 0)) / 2;
            for (const item of line) {
                dot(x + 9, y, 5, color(item.index));
                ctx.fillStyle = ink;
                ctx.fillText(item.label, x + 21, y, item.size - 28);
                x += item.size;
            }
        });
        if (pie) bottom = h - space;
        else top += space + 9;
    }
    if (pie) {
        const vals = chart.data.map((r) => Number(r[chart.valueKey!]));
        const largest = Math.max(...vals);
        const sum = vals.reduce((s, v) => s + v / largest, 0);
        const x = w / 2,
            y = bottom / 2,
            outer = Math.min(w / 2 - 12, bottom * 0.39),
            inner = outer * 0.513;
        let angle = 0;
        vals.forEach((v, index) => {
            const start = angle;
            angle += (2 * Math.PI * (v / largest)) / sum;
            const end = angle,
                mid = (start + end) / 2;
            if (end === start) return;
            ctx.beginPath();
            ctx.arc(x, y, outer, start - Math.PI / 2, end - Math.PI / 2);
            ctx.arc(x, y, inner, end - Math.PI / 2, start - Math.PI / 2, true);
            ctx.closePath();
            ctx.fillStyle = color(index);
            ctx.fill();
            ctx.strokeStyle = surface;
            ctx.lineWidth = 2;
            ctx.stroke();
            hits.push({
                index,
                x: x + Math.sin(mid) * outer * 0.75,
                y: y - Math.cos(mid) * outer * 0.75,
                distance: (a, b) => {
                    const r = Math.hypot(a - x, b - y),
                        t = (Math.atan2(a - x, y - b) + 2 * Math.PI) % (2 * Math.PI);
                    return r >= inner && r <= outer && t >= start && t < end ? 0 : Infinity;
                },
            });
        });
        return hits;
    }
    const keys = chart.series.flatMap((s) =>
        s.band ? [s.dataKey, s.band.lowerKey, s.band.upperKey] : [s.dataKey],
    );
    const values = chart.data.flatMap((row) => keys.map((k) => Number(row[k])));
    const [low, high] = chartDomain(values, bar, chart.yAxisMin, chart.yAxisMax);
    const suffix = chart.series.every((s) => s.valueSuffix === chart.series[0].valueSuffix)
        ? (chart.series[0].valueSuffix ?? "")
        : "";
    const ticks = Array.from({ length: 5 }, (_, i) => tick(low * (1 - i / 4) + high * (i / 4)) + suffix);
    const side = horizontal ? chart.xAxisLabel : chart.yAxisLabel;
    const base = horizontal ? chart.yAxisLabel : chart.xAxisLabel;
    if (base) bottom -= 22;
    const left = Math.min(
        w * 0.48,
        Math.max(...(horizontal ? labels : ticks).map((t) => ctx.measureText(t).width)) + 12 + (side ? 20 : 0),
    );
    const right = w - (horizontal ? 22 : 10);
    const range = (v: number) =>
        horizontal
            ? left + ratio(v, low, high) * (right - left)
            : bottom - ratio(v, low, high) * (bottom - top);
    const slot = (horizontal ? bottom - top : right - left) / labels.length;
    const numeric = scatter || (!bar && chart.data.every((r) => typeof r[category] === "number"));
    const xs = labels.map(Number);
    const [xMin, xMax] = scatter ? chartDomain(xs, false) : [Math.min(...xs), Math.max(...xs)];
    const position = (i: number) =>
        numeric
            ? left + 8 + ratio(xs[i], xMin, xMax) * (right - left - 16)
            : !bar && labels.length > 1
              ? left + 10 + (i * (right - left - 20)) / (labels.length - 1)
              : (horizontal ? top : left) + (i + 0.5) * slot;
    ctx.setLineDash([3, 3]);
    ctx.strokeStyle = grid;
    ctx.fillStyle = ink;
    ticks.forEach((t, i) => {
        const x = left + ((right - left) * i) / 4,
            y = bottom - ((bottom - top) * i) / 4;
        ctx.beginPath();
        if (horizontal) {
            ctx.moveTo(x, top);
            ctx.lineTo(x, bottom);
        } else {
            ctx.moveTo(left, y);
            ctx.lineTo(right, y);
        }
        ctx.stroke();
        ctx.textAlign = horizontal ? "center" : "right";
        ctx.fillText(
            t,
            horizontal ? x : left - 8,
            horizontal ? bottom + 18 : y,
            horizontal ? (right - left) / 4 - 2 : left - 10,
        );
    });
    ctx.setLineDash([]);
    const categoryLabels = scatter
        ? Array.from({ length: 5 }, (_, i) => tick(xMin * (1 - i / 4) + (xMax * i) / 4))
        : labels;
    let last = -Infinity;
    categoryLabels.forEach((label, i) => {
        const p = scatter ? left + 8 + ((right - left - 16) * i) / 4 : position(i);
        const size = horizontal ? font + 5 : ctx.measureText(label).width + 3;
        if (p - size / 2 < last) return;
        last = p + size / 2;
        ctx.textAlign = horizontal ? "right" : "center";
        ctx.fillText(
            label,
            horizontal ? left - 8 : p,
            horizontal ? p : bottom + 18,
            horizontal ? left - 10 : Math.min(w * 0.45, 2 * Math.min(p, w - p)),
        );
    });
    ctx.textAlign = "center";
    if (base) ctx.fillText(base, (left + right) / 2, h - 12, right - left);
    if (side) {
        ctx.save();
        ctx.translate(10, (top + bottom) / 2);
        ctx.rotate(-Math.PI / 2);
        ctx.fillText(side, 0, 0, bottom - top);
        ctx.restore();
    }
    chart.series.forEach((series, j) => {
        const paint = color(j);
        const points = chart.data.map((row, i) => ({ p: position(i), v: range(Number(row[series.dataKey])) }));
        // Interval bounds inform the scale and inspection data only.
        if (chart.chartType === "line") {
            ctx.beginPath();
            points.forEach(({ p, v }) => ctx.lineTo(p, v));
            ctx.strokeStyle = paint;
            ctx.lineWidth = 2;
            ctx.stroke();
        }
        points.forEach(({ p, v }, index) => {
            const x = horizontal ? v : p,
                y = horizontal ? p : v;
            hits.push({
                index,
                x,
                y,
                distance: (a, b) =>
                    scatter
                        ? Math.hypot(a - x, b - y)
                        : Math.abs((horizontal ? b : a) - p) + Math.hypot(x - a, y - b) * 0.0001,
            });
            if (bar) {
                const thickness = (slot * 0.76) / chart.series.length;
                const start = p + (j - chart.series.length / 2) * thickness;
                const zero = range(0),
                    extent = Math.abs(v - zero);
                const bx = horizontal ? Math.min(v, zero) : start,
                    by = horizontal ? start : Math.min(v, zero);
                const bw = horizontal ? extent : thickness * 0.92,
                    bh = horizontal ? thickness * 0.92 : extent;
                const gradient = ctx.createLinearGradient(bx, by, bx, by + bh);
                gradient.addColorStop(0, paint);
                gradient.addColorStop(1, paint + "e6");
                ctx.fillStyle = gradient;
                ctx.beginPath();
                ctx.roundRect(bx, by, bw, bh, Math.min(8, thickness * 0.12));
                ctx.fill();
            } else {
                dot(x, y, scatter ? 4.5 : 4, paint);
                if (!scatter) {
                    ctx.strokeStyle = surface;
                    ctx.lineWidth = 1.5;
                    ctx.stroke();
                }
            }
        });
    });
    return hits;
}
