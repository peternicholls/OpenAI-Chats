"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { api } from "@/services/api";

function Distribution({ title, totals }: { title: string; totals: Map<string, number> }) {
    const [sort, setSort] = useState("default");
    const rows = [...totals];
    const total = rows.reduce((sum, [, count]) => sum + count, 0);
    if (sort === "count") rows.sort((a, b) => b[1] - a[1]);
    if (sort === "reverse") rows.reverse();
    return (
        <section className="min-w-0 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
                <h2 className="font-semibold">{title}</h2>
                <select aria-label={"Sort " + title} value={sort} onChange={e => setSort(e.target.value)}
                    className="rounded-md border bg-background p-2 text-sm">
                    <option value="default">Default order</option>
                    <option value="reverse">Reverse order</option>
                    <option value="count">Most conversations</option>
                </select>
            </div>
            <div className="max-h-80 space-y-3 overflow-auto pr-3">
                {rows.map(([label, count]) => (
                    <div key={label} className="space-y-1 text-sm">
                        <div className="flex justify-between gap-3">
                            <span className="wrap-anywhere">{label}</span>
                            <span className="shrink-0 tabular-nums">{count.toLocaleString()} · {(100 * count / total).toFixed(1)}%</span>
                        </div>
                        <div className="h-1.5 overflow-hidden rounded-full bg-muted">
                            <div className="h-full rounded-full bg-primary" style={{ width: count / total * 100 + "%" }} />
                        </div>
                    </div>
                ))}
            </div>
        </section>
    );
}

export default function StatisticsPage() {
    const [year, setYear] = useState("");
    const [resolvedOnly, setResolvedOnly] = useState(false);
    const [label, setLabel] = useState("");
    const { data, isError } = useQuery({
        queryKey: ["archive", "statistics", year], queryFn: () => api.archiveStatistics(year),
    });
    if (!data) return <p>{isError ? "Could not calculate statistics." : "Calculating statistics…"}</p>;
    const months = new Map<string, number>();
    const models = new Map<string, number>();
    let chats = 0, messages = 0;
    for (const group of data.groups) {
        const month = group.month ?? "Date unavailable";
        const model = group.model || "Not recorded";
        months.set(month, (months.get(month) ?? 0) + group.chats);
        models.set(model, (models.get(model) ?? 0) + group.chats);
        chats += group.chats;
        messages += group.messages;
    }
    const replies = data.replies.filter(row => !resolvedOnly || row.resolved);
    const total = replies.reduce((sum, row) => sum + row.replies, 0);
    const labels = [...new Set(replies.map(row => row.model || "Not recorded"))];
    return (
        <div className="mx-auto max-w-6xl space-y-8">
            <div className="flex flex-wrap items-center justify-between gap-3">
                <h1 className="text-2xl font-bold">Statistics</h1>
                <label className="text-sm">Chat start year (UTC){" "}
                    <select value={year} className="rounded-md border bg-background p-2"
                        onChange={e => { setYear(e.target.value); setLabel(""); }}>
                        <option value="">All years</option>
                        {data.years.map(y => <option key={y}>{y}</option>)}
                    </select>
                </label>
            </div>
            <dl className="flex flex-wrap gap-8 border-y py-5">
                {[["Conversations", chats], ["Visible user and assistant messages", messages]].map(([name, value]) => (
                    <div key={name}><dt className="text-sm text-muted-foreground">{name}</dt>
                        <dd className="text-2xl font-semibold">{value.toLocaleString()}</dd></div>
                ))}
            </dl>
            <div className="grid gap-8 lg:grid-cols-2">
                <Distribution title="Conversations over time" totals={months} />
                <Distribution title="Default models" totals={models} />
            </div>
            <section className="space-y-4 border-t pt-6">
                <h2 className="font-semibold">Models recorded on replies</h2>
                <div className="flex flex-wrap items-center gap-4 text-sm">
                    <select aria-label="Recorded label" className="rounded-md border bg-background p-2" value={label}
                        onChange={e => setLabel(e.target.value)}>
                        <option value="">All recorded labels</option>
                        {labels.map(name => <option key={name}>{name}</option>)}
                    </select>
                    <label><input type="checkbox" checked={resolvedOnly}
                        onChange={e => { setResolvedOnly(e.target.checked); setLabel(""); }} /> Only replies with a recorded resolution</label>
                </div>
                {!total ? <p>No matching replies.</p> : <div className="overflow-auto">
                    <table className="w-full text-left text-sm whitespace-nowrap [&_td]:p-2 [&_th]:p-2">
                        <thead><tr><th>Model</th><th>Resolved model</th><th>Replies</th><th>Share</th><th>Chats</th></tr></thead>
                        <tbody>{replies.filter(row => !label || (row.model || "Not recorded") === label).map((row, i) => (
                            <tr key={i} className="border-t">
                                <td>{row.model || "Not recorded"}</td><td>{row.resolved || "—"}</td>
                                <td>{row.replies.toLocaleString()}</td><td>{(100 * row.replies / total).toFixed(1)}%</td>
                                <td>{row.chats.toLocaleString()}</td>
                            </tr>
                        ))}</tbody>
                    </table>
                </div>}
            </section>
        </div>
    );
}
