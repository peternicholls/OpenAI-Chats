"use client";
import styles from "./charts.module.css";
import { useId, type PointerEvent, useEffect, useRef, useState } from "react";
import type { ChartData } from "./types";
import { color, drawChart, type Hit } from "./chartDrawing";
import { FigureTools, saveImage } from "./FigureTools";

export function chartPng(chart: ChartData) {
    const canvas = document.createElement("canvas");
    canvas.width = 1800;
    canvas.height = 1080;
    const ctx = canvas.getContext("2d");
    if (!ctx) throw new Error("Canvas is unavailable");
    ctx.scale(2, 2);
    ctx.fillStyle = "white";
    ctx.fillRect(0, 0, 900, 540);
    ctx.translate(20, 20);
    drawChart(ctx, chart, 860, 500, false, true);
    return canvas.toDataURL("image/png");
}

export function Chart({
    chart,
    expanded = false,
    title: suppliedTitle,
    dark,
}: {
    chart: ChartData;
    expanded?: boolean;
    title?: string;
    dark?: boolean;
}) {
    const instructions = useId();
    const canvas = useRef<HTMLCanvasElement>(null);
    const hits = useRef<Hit[]>([]);
    const [active, setActive] = useState<Hit | null>(null);
    const [table, setTable] = useState(false);
    const category = (chart.nameKey ?? chart.xKey)!;
    const pie = chart.chartType === "pie";
    const title =
        suppliedTitle ??
        (chart.layout === "vertical"
            ? "Horizontal bar chart"
            : { bar: "Bar chart", line: "Line chart", scatter: "Scatter plot", pie: "Pie chart" }[
                  chart.chartType
              ]);
    const columns = chart.series.flatMap((series) => {
        const label = series.label ?? series.dataKey;
        const suffix = series.valueSuffix ?? "";
        const value = { key: series.dataKey, label, suffix };
        if (!series.band) return [value];
        return [
            value,
            { key: series.band.lowerKey, label: label + " lower bound", suffix },
            { key: series.band.upperKey, label: label + " upper bound", suffix },
        ];
    });
    useEffect(() => {
        const el = canvas.current;
        const ctx = el?.getContext("2d");
        if (!el || !ctx) return;
        const paint = () => {
            const w = el.clientWidth,
                h = el.clientHeight;
            if (!w || !h) return;
            const dpr = Math.min(window.devicePixelRatio || 1, 2);
            el.width = Math.round(w * dpr);
            el.height = Math.round(h * dpr);
            ctx.scale(dpr, dpr);
            hits.current = drawChart(
                ctx,
                chart,
                w,
                h,
                dark ?? document.documentElement.classList.contains("dark"),
                false,
                !dark && document.documentElement.classList.contains("soft"),
            );
            setActive(null);
        };
        const resize = new ResizeObserver(paint);
        resize.observe(el);
        const theme = new MutationObserver(paint);
        theme.observe(document.documentElement, { attributes: true, attributeFilter: ["class", "style"] });
        paint();
        return () => {
            resize.disconnect();
            theme.disconnect();
        };
    }, [chart, dark]);
    function inspectPoint(e: PointerEvent<HTMLCanvasElement>) {
        const r = e.currentTarget.getBoundingClientRect();
        const x = e.clientX - r.left,
            y = e.clientY - r.top;
        let nearest: Hit | null = null,
            best = Infinity;
        for (const hit of hits.current) {
            const d = hit.distance(x, y);
            if (d < best) {
                best = d;
                nearest = hit;
            }
        }
        setActive(nearest);
    }
    const row = active && chart.data[active.index];
    return (
        <figure
            className={styles.plot}
            data-expanded={expanded}
            data-dark={dark}
            data-testid="transcript-chart"
        >
            <span id={instructions} className={styles.srOnly}>
                Move the pointer or use the arrow keys to explore values.
            </span>
            <figcaption className={styles.srOnly}>{title}</figcaption>
            <FigureTools
                title={title}
                dark={dark}
                download={() => saveImage(chartPng(chart), title + ".png")}
                table={table}
                toggleTable={() => {
                    setActive(null);
                    setTable(!table);
                }}
                expanded={!expanded && <Chart chart={chart} expanded title={title} dark={dark} />}
            />
            <div hidden={table} className={styles.relative}>
                <canvas
                    ref={canvas}
                    role="img"
                    aria-label={title}
                    tabIndex={0}
                    aria-describedby={instructions}
                    className={styles.canvas}
                    onPointerDown={inspectPoint}
                    onPointerMove={inspectPoint}
                    onPointerLeave={(e) => {
                        if (e.pointerType !== "touch") setActive(null);
                    }}
                    onBlur={() => setActive(null)}
                    onKeyDown={(e) => {
                        if (e.key === "Escape") {
                            setActive(null);
                            return;
                        }
                        if (!["ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown"].includes(e.key)) return;
                        e.preventDefault();
                        const delta = e.key === "ArrowLeft" || e.key === "ArrowUp" ? -1 : 1;
                        const index = active
                            ? (active.index + delta + chart.data.length) % chart.data.length
                            : 0;
                        setActive(hits.current.find((h) => h.index === index) ?? null);
                    }}
                />
                {active && row && (
                    <div
                        role="tooltip"
                        aria-live="polite"
                        className={styles.tooltip}
                        style={{
                            left: `clamp(0px, ${active.x - 90}px, max(0px, 100% - 208px))`,
                            top: active.y > 170 ? active.y - 10 : active.y + 14,
                            transform: active.y > 170 ? "translateY(-100%)" : undefined,
                            maxWidth: "min(208px,100%)",
                        }}
                    >
                        <strong>{row[category]}</strong>
                        {chart.series.map((s, i) => (
                            <div key={s.dataKey} className={styles.entry}>
                                <span
                                    className={styles.dot}
                                    style={{ background: color(pie ? active.index : i) }}
                                />
                                <span>{s.label ?? s.dataKey}</span>
                                <span className={styles.number}>
                                    {s.valueFormat === "compact"
                                        ? new Intl.NumberFormat("en-GB", {
                                              notation: "compact",
                                              maximumFractionDigits: 2,
                                          }).format(Number(row[s.dataKey]))
                                        : row[s.dataKey]}
                                    {s.valueSuffix}
                                    {s.band && (
                                        <span style={{ display: "block", whiteSpace: "nowrap" }}>
                                            {row[s.band.lowerKey]}
                                            {s.valueSuffix}–{row[s.band.upperKey]}
                                            {s.valueSuffix}
                                        </span>
                                    )}
                                </span>
                            </div>
                        ))}
                    </div>
                )}
            </div>
            <div hidden={!table} className={styles.table} role="region" aria-label="Chart data" tabIndex={0}>
                <table>
                    <caption className={styles.srOnly}>{title} values</caption>
                    <thead>
                        <tr>
                            <th scope="col">{chart.xAxisLabel ?? category}</th>
                            {columns.map((column) => (
                                <th key={column.key} scope="col">
                                    {column.label}
                                </th>
                            ))}
                        </tr>
                    </thead>
                    <tbody>
                        {chart.data.map((r, i) => (
                            <tr key={i}>
                                <th scope="row">{r[category]}</th>
                                {columns.map((column) => (
                                    <td key={column.key}>
                                        {r[column.key]}
                                        {column.suffix}
                                    </td>
                                ))}
                            </tr>
                        ))}
                    </tbody>
                </table>
            </div>
        </figure>
    );
}
