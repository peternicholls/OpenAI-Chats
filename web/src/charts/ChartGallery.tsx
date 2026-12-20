"use client";

import { useState, type ReactNode, type PointerEvent } from "react";
import { ChevronDown, ChevronLeft, ChevronRight } from "lucide-react";
import { DropdownMenu } from "radix-ui";
import { Chart } from "./Chart";
import { FigureTools, saveImage } from "./FigureTools";
import type { ChartData } from "./types";
import styles from "./charts.module.css";

/** Coordinates and optional hit-area dimensions are fractions of the image. */
export interface Observation {
    x: number;
    y: number;
    width: number;
    height: number;
    label: string;
    value: string;
}
export interface ImageSlide {
    label: string;
    detail?: string;
    src: string;
    filename?: string;
    observations?: readonly Observation[];
}
export type GallerySlide = ImageSlide | { label: string; detail?: string; chart: ChartData };

function InspectImage({ slide }: { slide: ImageSlide }) {
    const [active, setActive] = useState<number | null>(null);
    const data = slide.observations ?? [];
    const mark = active === null ? null : data[active];
    function inspect(e: PointerEvent<HTMLDivElement>) {
        const r = e.currentTarget.getBoundingClientRect();
        const x = (e.clientX - r.left) / r.width,
            y = (e.clientY - r.top) / r.height;
        let best = Infinity,
            match: number | null = null;
        data.forEach((d, i) => {
            const dx = Math.abs(x - d.x),
                dy = Math.abs(y - d.y);
            if (dx > d.width / 2 || dy > d.height / 2) return;
            const distance = Math.hypot(dx * r.width, dy * r.height);
            if (distance < best) {
                best = distance;
                match = i;
            }
        });
        setActive(match);
    }
    return (
        <div
            className={styles.imageFrame}
            tabIndex={data.length ? 0 : undefined}
            onPointerMove={inspect}
            onPointerDown={inspect}
            onPointerLeave={(e) => {
                if (e.pointerType !== "touch") setActive(null);
            }}
            onBlur={() => setActive(null)}
            onKeyDown={(e) => {
                if (e.key === "Escape") setActive(null);
                if (!data.length || !["ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown"].includes(e.key))
                    return;
                e.preventDefault();
                const step = e.key === "ArrowRight" || e.key === "ArrowDown" ? 1 : -1;
                setActive(active === null ? 0 : (active + step + data.length) % data.length);
            }}
        >
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src={slide.src} alt={slide.label} />
            {mark && (
                <>
                    <span
                        aria-hidden
                        className={styles.marker}
                        style={{ left: mark.x * 100 + "%", top: mark.y * 100 + "%" }}
                    />
                    <div
                        role="tooltip"
                        aria-live="polite"
                        className={styles.tooltip}
                        style={{
                            left: `clamp(0px, calc(${mark.x * 100}% - 92px), max(0px, 100% - 220px))`,
                            top: mark.y * 100 + "%",
                            transform: mark.y > 0.5 ? "translateY(calc(-100% - 12px))" : "translateY(12px)",
                        }}
                    >
                        <strong>{mark.label}</strong>
                        <div>{mark.value}</div>
                    </div>
                </>
            )}
        </div>
    );
}

function ImagePanel({
    slide,
    dark,
    note,
    extra,
}: {
    slide: ImageSlide;
    dark?: boolean;
    note?: ReactNode;
    extra?: ReactNode;
}) {
    const [table, setTable] = useState(false);
    const rows = slide.observations ?? [];
    return (
        <>
            {table ? (
                <div className={styles.table} tabIndex={0}>
                    <table aria-label={slide.label + " values"}>
                        <thead>
                            <tr>
                                <th scope="col">Item</th>
                                <th scope="col">Value</th>
                            </tr>
                        </thead>
                        <tbody>
                            {rows.map((d, i) => (
                                <tr key={i}>
                                    <th scope="row">{d.label}</th>
                                    <td>{d.value}</td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </div>
            ) : (
                <InspectImage slide={slide} />
            )}
            <div className={styles.footer}>
                <span>{note}</span>
                <FigureTools
                    inline
                    dark={dark}
                    title={slide.label}
                    download={() => saveImage(slide.src, slide.filename ?? slide.label)}
                    expanded={<InspectImage slide={slide} />}
                    table={table}
                    toggleTable={rows.length ? () => setTable(!table) : undefined}
                    extra={extra}
                />
            </div>
        </>
    );
}

export interface ChartGalleryProps {
    title: string;
    slides: readonly GallerySlide[];
    dark?: boolean;
    note?: ReactNode;
    initialIndex?: number;
    onChange?: (index: number) => void;
    source?: string;
    selectionLabel?: string;
}

export function ChartGallery({
    title,
    slides,
    dark,
    note,
    initialIndex = 0,
    onChange,
    source,
    selectionLabel = "Chart type",
}: ChartGalleryProps) {
    const [selected, setSelected] = useState(initialIndex);
    const [sourceOpen, setSourceOpen] = useState(false);
    if (!slides.length) return null;
    const index = slides[selected] ? selected : 0;
    const slide = slides[index];
    function select(i: number) {
        const next = (i + slides.length) % slides.length;
        setSelected(next);
        onChange?.(next);
    }
    return (
        <section aria-label={title} className={styles.gallery} data-dark={dark} data-testid="chart-gallery">
            <div className={styles.header}>
                <label className={styles.picker}>
                    <select
                        aria-label={selectionLabel}
                        value={index}
                        onChange={(e) => select(Number(e.currentTarget.value))}
                    >
                        {slides.map((s, i) => (
                            <option key={i} value={i}>
                                {s.label}
                            </option>
                        ))}
                    </select>
                    <ChevronDown size={17} aria-hidden />
                </label>
                {slides.length > 1 && (
                    <div className={styles.nav}>
                        <button type="button" aria-label="Previous chart" onClick={() => select(index - 1)}>
                            <ChevronLeft size={17} />
                        </button>
                        <span aria-live="polite" aria-atomic="true">
                            {index + 1} / {slides.length}
                            <span className={styles.srOnly}> {slide.label}</span>
                        </span>
                        <button type="button" aria-label="Next chart" onClick={() => select(index + 1)}>
                            <ChevronRight size={17} />
                        </button>
                    </div>
                )}
            </div>
            {slide.detail && <p className={styles.description}>{slide.detail}</p>}
            {"chart" in slide ? (
                <Chart key={index} chart={slide.chart} title={slide.label} dark={dark} />
            ) : (
                <ImagePanel
                    key={index}
                    slide={slide}
                    dark={dark}
                    note={note}
                    extra={
                        source && (
                            <DropdownMenu.Item onSelect={() => setSourceOpen(!sourceOpen)}>
                                {sourceOpen ? "Hide saved application source" : "View saved application source"}
                            </DropdownMenu.Item>
                        )
                    }
                />
            )}
            {sourceOpen && source && <pre className={styles.source}>{source}</pre>}
        </section>
    );
}
