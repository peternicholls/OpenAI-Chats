import { ArchivedChecklist } from "./ArchivedChecklist";
import { useState } from "react";
import type { ScenarioSegment, LocationsSegment, ChecklistSegment, UsageSegment } from "@/types";
import region from "./midlands.json";

function UsageFilter({ model }: { model: UsageSegment }) {
    const [level, setLevel] = useState("All");
    const rows = model.rows.filter((row) => level === "All" || row.level === level);
    const tokens = rows.reduce((sum, row) => sum + row.tokens, 0);
    const responses = rows.reduce((sum, row) => sum + row.responses, 0);
    return (
        <>
            <label className="flex flex-wrap items-center justify-between gap-2 text-sm">
                Thinking level
                <select
                    className="rounded-md border border-border bg-card px-3 py-2"
                    value={level}
                    onChange={(e) => setLevel(e.target.value)}
                >
                    {Object.entries(model.options).map(([key, label]) => (
                        <option key={key} value={key}>
                            {label}
                        </option>
                    ))}
                </select>
            </label>
            {rows.length === 0 && (
                <p className="text-sm text-muted-foreground">No recorded activity for this thinking level.</p>
            )}
            {rows.map((row, i) => (
                <div key={i} className="space-y-1 text-sm tabular-nums">
                    <div className="flex justify-between gap-2 font-medium">
                        <span>{row.period}</span>
                        <strong>{(row.tokens / 1e6).toFixed(3)}m</strong>
                    </div>
                    <div className="flex flex-wrap justify-between gap-1 text-xs text-muted-foreground">
                        <span>
                            {row.model} · {row.level}
                        </span>
                        <span>{row.responses} responses</span>
                    </div>
                    <div className="h-3 overflow-hidden rounded-sm bg-muted">
                        <div
                            className="h-full rounded-sm"
                            style={{
                                width: `${(row.tokens / model.maximum) * 100}%`,
                                backgroundColor: row.color,
                            }}
                        />
                    </div>
                </div>
            ))}
            <div aria-live="polite" className="border-t border-border pt-3 text-sm tabular-nums">
                <strong className="flex flex-wrap justify-between gap-1">
                    Filtered total<span>{tokens.toLocaleString("en-GB")} tokens</span>
                </strong>
                <span className="text-xs text-muted-foreground">{responses} responses</span>
            </div>
        </>
    );
}

function Scenario({ model }: { model: ScenarioSegment }) {
    const [coverage, setCoverage] = useState(model.initial);
    const outcomes = model.baseline + model.gain * coverage;
    const rows = [
        ["Without programme", model.baseline, "#89949b"],
        ["With programme", outcomes, "#287c9e"],
    ] as const;
    return (
        <>
            <p className="text-sm text-muted-foreground">{model.assumption}</p>
            <label className="block">
                <span className="flex justify-between font-medium">
                    Support coverage
                    <span className="text-blue-700 dark:text-blue-300 tabular-nums">{coverage}%</span>
                </span>
                <input
                    type="range"
                    aria-label="Support coverage"
                    aria-valuetext={coverage + "%"}
                    min={0}
                    max={100}
                    step={model.step}
                    value={coverage}
                    onChange={(event) => setCoverage(event.currentTarget.valueAsNumber)}
                    className="block h-8 w-full cursor-pointer accent-[#287c9e] dark:accent-sky-400"
                />
                <span className="flex justify-between text-xs text-muted-foreground" aria-hidden="true">
                    <span>0%</span>
                    <span>50%</span>
                    <span>100%</span>
                </span>
            </label>
            <div
                aria-live="polite"
                aria-atomic="true"
                className="grid grid-cols-2 gap-3 border-t border-border pt-4 text-xs text-muted-foreground"
            >
                <div className="flex flex-col">
                    People supported
                    <strong className="mt-auto block text-2xl tabular-nums text-foreground">
                        {(coverage * 10).toLocaleString("en-GB")}
                    </strong>
                </div>
                <div className="flex flex-col">
                    Modelled positive outcomes
                    <strong className="mt-auto block text-2xl tabular-nums text-emerald-700 dark:text-emerald-400">
                        {outcomes}
                    </strong>
                </div>
            </div>
            <svg
                viewBox="0 0 320 113"
                className="mx-auto block w-full max-w-[560px]"
                role="img"
                aria-label={`Without programme ${model.baseline}, with programme ${outcomes}`}
            >
                {rows.map(([label, value, color], i) => {
                    const bar = value * 0.3;
                    return (
                        <g key={label} transform={`translate(10 ${i * 53})`}>
                            <text y="15" fontSize="11" fill="currentColor">
                                {label}
                            </text>
                            <rect y="23" width="300" height="20" rx="4" fill="#89949b22" />
                            <rect y="23" width={bar} height="20" rx="4" fill={color} />
                            <text
                                x={bar > 266 ? bar - 6 : bar + 7}
                                y="37"
                                textAnchor={bar > 266 ? "end" : "start"}
                                fontSize="12"
                                fill={bar > 266 ? "white" : "currentColor"}
                            >
                                {value}
                            </text>
                        </g>
                    );
                })}
            </svg>
            <div className="rounded-lg bg-muted p-3 text-xs text-muted-foreground">
                Additional modelled positive outcomes
                <strong className="block text-xl text-emerald-700 dark:text-emerald-400">
                    +{outcomes - model.baseline}
                </strong>
            </div>
            <p className="text-xs text-muted-foreground">{model.caption}</p>
        </>
    );
}

// Natural Earth 1:10m populated places (5.1.2) and simplified admin-1 boundaries
// (5.1.1). The fixed regional extent is 4.65°W–0.35°E, 51.96°N–54.06°N.
const cities = new Map([
    ["Manchester", [-2.249933, 53.502361]],
    ["Stoke-on-Trent", [-2.180007, 53.000368]],
    ["Birmingham", [-1.921943, 52.47692]],
]);

function Locations({ map }: { map: LocationsSegment }) {
    const [selected, setSelected] = useState<number | null>(null);
    const markers = map.points.flatMap(({ name, address }, index) => {
        const coords = cities.get(name);
        if (!coords || !/\b(?:United Kingdom|England|UK)$/i.test(address.trim())) return [];
        return [{ index, name, x: (coords[0] + 4.65) * 84, y: (54.06 - coords[1]) * 140 }];
    });
    return (
        <>
            {markers.length > 0 && (
                <svg
                    viewBox="0 0 420 294"
                    className="block w-full rounded-lg bg-sky-100 dark:bg-sky-950"
                    role="img"
                    aria-label={"Regional map of England showing " + markers.map((p) => p.name).join(", ")}
                >
                    <path
                        d={region.land}
                        fillRule="evenodd"
                        className="fill-stone-100 stroke-stone-400 dark:fill-slate-800 dark:stroke-slate-500"
                    />
                    <path
                        d={region.borders}
                        fill="none"
                        strokeWidth=".65"
                        className="stroke-stone-300 dark:stroke-slate-600"
                    />
                    <g fill="currentColor" fontSize="11" opacity=".65" letterSpacing="2">
                        <text x="45" y="207">
                            WALES
                        </text>
                        <text x="279" y="176">
                            ENGLAND
                        </text>
                        <text x="391" y="24">
                            N
                        </text>
                        <path d="M396 29 l-5 14 5-3 5 3 Z" />
                    </g>
                    {markers.map(({ index, x, y, name }) => (
                        <g
                            key={index}
                            transform={`translate(${x} ${y})`}
                            className="cursor-pointer"
                            onClick={() => setSelected(index)}
                        >
                            <circle r={index === selected ? 15 : 11} fill="#0284c7" opacity=".23" />
                            <circle
                                r={index === selected ? 8 : 6}
                                stroke="white"
                                strokeWidth={2}
                                fill={index === selected ? "#c2410c" : "#0369a1"}
                            />
                            <text
                                x={name === "Stoke-on-Trent" ? -18 : 18}
                                y={5}
                                textAnchor={name === "Stoke-on-Trent" ? "end" : "start"}
                                fontSize="16"
                                fontWeight="600"
                                paintOrder="stroke"
                                strokeWidth={4}
                                strokeLinejoin="round"
                                className="fill-foreground stroke-stone-100 dark:stroke-slate-800"
                            >
                                {name}
                            </text>
                        </g>
                    ))}
                </svg>
            )}
            <ul className="space-y-1">
                {map.points.map(({ name, address }, index) => {
                    const marker = markers.some((m) => m.index === index);
                    const label = (
                        <>
                            <strong className="font-medium">{name}</strong>
                            <span className="block text-xs text-muted-foreground">{address}</span>
                        </>
                    );
                    return (
                        <li key={index}>
                            {marker ? (
                                <button
                                    type="button"
                                    aria-pressed={selected === index}
                                    onClick={() => setSelected(selected === index ? null : index)}
                                    className="w-full rounded-md px-3 py-2 text-left text-sm hover:bg-muted aria-pressed:bg-muted"
                                >
                                    {label}
                                </button>
                            ) : (
                                <div className="px-3 py-2 text-sm">{label} · No offline position</div>
                            )}
                        </li>
                    );
                })}
            </ul>
            {markers.length > 0 && (
                <p className="text-xs text-muted-foreground">Approximate city centres · Natural Earth</p>
            )}
        </>
    );
}

export function TranscriptWidget({
    segment,
}: {
    segment: ScenarioSegment | LocationsSegment | ChecklistSegment | UsageSegment;
}) {
    return (
        <figure
            data-widget={segment.kind}
            className="min-w-0 space-y-4 rounded-xl border border-border p-4 text-foreground"
        >
            <figcaption className="text-base font-semibold">{segment.title}</figcaption>
            {segment.kind === "usage-filter" ? (
                <UsageFilter model={segment} />
            ) : segment.kind === "checklist" ? (
                <ArchivedChecklist model={segment} />
            ) : segment.kind === "scenario" ? (
                <Scenario model={segment} />
            ) : (
                <Locations map={segment} />
            )}
            <details className="text-xs text-muted-foreground">
                <summary className="cursor-pointer">View saved source</summary>
                <pre className="mt-2 max-h-64 overflow-auto whitespace-pre-wrap wrap-anywhere">
                    {segment.source}
                </pre>
            </details>
        </figure>
    );
}
