"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Button } from "@/components/ui/button";
import { api } from "@/services/api";
import type { AuxiliaryCorpus } from "@/types";

const corpora: Record<AuxiliaryCorpus, string> = {
    library: "Library",
    codex: "Codex",
    shared_conversations: "Shared conversations",
    message_feedback: "Message feedback",
    group_chats: "Group chats",
    sites: "Sites",
    conversation_summaries: "Conversation summaries",
};

export function ArchiveRecords() {
    const [corpus, setCorpus] = useState<AuxiliaryCorpus>("library");
    const [pages, setPages] = useState<(string | undefined)[]>([undefined]);
    const cursor = pages.at(-1);
    const { data, isPending, isError, refetch } = useQuery({
        queryKey: ["archive", "records", corpus, cursor],
        queryFn: () => api.getArchiveRecords(corpus, cursor),
    });
    return (
        <section className="mx-auto max-w-4xl space-y-5">
            <div className="flex flex-wrap items-center justify-between gap-3">
                <h1 className="text-xl font-semibold">Archive records</h1>
                <label className="flex items-center gap-2 text-sm">
                    Corpus
                    <select
                        className="rounded-md border bg-background p-2"
                        value={corpus}
                        onChange={(event) => {
                            setCorpus(event.target.value as AuxiliaryCorpus);
                            setPages([undefined]);
                        }}
                    >
                        {Object.entries(corpora).map(([id, label]) => <option key={id} value={id}>{label}</option>)}
                    </select>
                </label>
            </div>
            {isPending && <p role="status">Loading records…</p>}
            {isError && (
                <div role="alert" className="flex items-center gap-3">
                    Could not load archive records.
                    <Button variant="outline" size="sm" onClick={() => refetch()}>Retry</Button>
                </div>
            )}
            {data && (
                <>
                    {data.records.length === 0 && <p className="text-muted-foreground">No imported records in this corpus.</p>}
                    <ul className="space-y-3">
                        {data.records.map((record) => {
                            const title = record.fields.title ?? record.fields.file_name ?? record.fields.name;
                            return (
                                <li key={`${record.source_id}-${record.revision}`} className="space-y-2 rounded-md border p-4 wrap-anywhere">
                                    <h2 className="font-medium">{String(title ?? record.source_id)}</h2>
                                    {title !== undefined && <p className="text-sm text-muted-foreground">{record.source_id}</p>}
                                    <dl className="grid grid-cols-[minmax(5rem,max-content)_1fr] gap-x-3 gap-y-1 text-sm">
                                        {Object.entries(record.fields).filter(([key]) =>
                                            !(title !== undefined && ["title", "file_name", "name"].includes(key) && record.fields[key] === title)
                                        ).map(([key, value]) => (
                                            <div key={key} className="contents">
                                                <dt className="text-muted-foreground">{key.replaceAll("_", " ")}</dt>
                                                <dd>{String(value)}</dd>
                                            </div>
                                        ))}
                                    </dl>
                                    <details className="text-sm text-muted-foreground">
                                        <summary className="cursor-pointer">Export provenance</summary>
                                        <ul>
                                            {record.provenance.map((source) => (
                                                <li key={`${source.export_id}-${source.member}-${source.record_index}`}>
                                                    <span>{source.member}</span> · export {source.export_id.slice(0, 12)}
                                                </li>
                                            ))}
                                        </ul>
                                    </details>
                                </li>
                            );
                        })}
                    </ul>
                    {(pages.length > 1 || data.next_cursor) && (
                        <nav aria-label="Record pages" className="flex items-center gap-3">
                            <Button variant="outline" disabled={pages.length === 1} onClick={() => setPages(p => p.slice(0, -1))}>
                                Previous page
                            </Button>
                            <Button variant="outline" disabled={!data.next_cursor}
                                onClick={() => setPages(p => [...p, data.next_cursor ?? undefined])}>
                                Next page
                            </Button>
                        </nav>
                    )}
                </>
            )}
        </section>
    );
}
