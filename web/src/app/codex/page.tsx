"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { api } from "@/services/api";
import { Input } from "@/components/ui/input";
import type { CodexSession } from "@/types";

function messages(session: CodexSession) {
    return session.turns.map(turn => {
        const items = turn.input_items ?? turn.output_items ?? [];
        const text = items.flatMap(item => [
            item.pr_title,
            ...(item.content ?? []).map(part => part.text),
        ]).filter(Boolean).join("\n\n");
        const changes = items.map(item => item.output_diff ?? item.files)
            .filter(Boolean).map(value => typeof value === "string" ? value : JSON.stringify(value, null, 2));
        return { ...turn, text, changes };
    });
}

export default function CodexPage() {
    const { data, isError } = useQuery({ queryKey: ["archive", "codex"], queryFn: () => api.codexSessions() });
    const [selected, select] = useState("");
    const [search, setSearch] = useState("");
    const [filter, setFilter] = useState("");
    if (!data) return <p>{isError ? "Could not load coding sessions." : "Loading sessions…"}</p>;
    const sessions = data.filter(task => task.title?.toLowerCase().includes(search.toLowerCase()) || !search);
    const current = sessions.find(task => task.id === selected) ?? sessions[0];
    const turns = current ? messages(current).filter(turn =>
        [turn.text, ...turn.changes].join("\n").toLowerCase().includes(filter.toLowerCase())) : [];

    return (
        <div className="grid h-full gap-6 md:grid-cols-[18rem_minmax(0,1fr)]">
            <aside className="flex min-h-0 flex-col gap-3 max-md:max-h-56">
                <h1 className="text-xl font-semibold">Codex tasks ({sessions.length})</h1>
                <Input aria-label="Search tasks" placeholder="Search tasks" value={search}
                    onChange={e => { setSearch(e.target.value); setFilter(""); }} />
                <div className="overflow-auto">
                    {sessions.map(task => (
                        <button key={task.id} aria-pressed={current === task}
                            className="block w-full rounded-lg p-3 text-left text-sm hover:bg-muted aria-pressed:bg-accent"
                            onClick={() => { select(task.id); setFilter(""); }}>
                            {task.title || "Untitled task"}
                            <span className="mt-1 block text-xs text-muted-foreground">
                                {task.turns.length} turns {task.archived && "· Archived"}
                            </span>
                        </button>
                    ))}
                </div>
            </aside>
            {current ? (
                <article key={current.id} className="min-w-0 space-y-4 md:overflow-auto md:px-5">
                    <h2 className="text-xl font-semibold">{current.title || "Untitled task"}</h2>
                    <details className="text-sm text-muted-foreground wrap-anywhere">
                        <summary className="cursor-pointer">Task details</summary>
                        Task ID {current.id}
                    </details>
                    <Input aria-label="Search messages" placeholder="Search messages" value={filter}
                        onChange={e => setFilter(e.target.value)} />
                    {!turns.length && <p>No matching messages in this task.</p>}
                    {turns.map(turn => (
                        <section key={turn.id} className="space-y-3 border-t py-4 text-sm wrap-anywhere">
                            <h3 className="font-semibold">{turn.role === "user" ? "You" : "Codex"}
                                <span className="ml-2 font-normal text-muted-foreground">{turn.branch_name} {turn.turn_status}</span>
                            </h3>
                            <p className="whitespace-pre-wrap leading-6">{turn.text}</p>
                            {turn.changes.map((change, index) => (
                                <details key={index}>
                                    <summary className="cursor-pointer">Files and changes</summary>
                                    <pre className="max-h-96 overflow-auto bg-muted p-3 text-xs">{change}</pre>
                                </details>
                            ))}
                        </section>
                    ))}
                </article>
            ) : <p>{data.length ? "No matching tasks." : "No Codex tasks found in this export."}</p>}
        </div>
    );
}
