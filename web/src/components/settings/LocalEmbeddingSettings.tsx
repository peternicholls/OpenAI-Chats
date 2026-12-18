"use client";

import { useEffect, useRef, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Button } from "@/components/ui/button";
import { useUpdateSettings } from "@/hooks/useSettings";
import { queryKeys } from "@/hooks/queryKeys";
import { api } from "@/services/api";
import type { LocalEmbeddingCoverage, LocalEmbeddingJob } from "@/types";

const jobKey = ["local-embeddings", "job"] as const;
const coverageKey = ["local-embeddings", "coverage"] as const;
const modelsKey = ["local-embeddings", "models"] as const;
const number = new Intl.NumberFormat();
const rateNumber = new Intl.NumberFormat(undefined, { maximumSignificantDigits: 3 });

const labels: Record<LocalEmbeddingJob["status"], string> = {
    running: "Running", pausing: "Pausing after batch", paused: "Paused",
    stopping: "Stopping after batch", stopped: "Stopped", complete: "Complete", error: "Needs attention",
};

const batchStates = {
    done: { label: "Batch done", color: "bg-emerald-600 dark:bg-emerald-400" },
    running: { label: "Running now", color: "bg-blue-600 dark:bg-blue-400" },
    waiting: { label: "Waiting", color: "bg-muted-foreground/30" },
    failed: { label: "Has failed messages", color: "border-2 border-red-600 dark:border-red-400" },
};

function isWorking(job: LocalEmbeddingJob | null | undefined) {
    return job?.status === "running" || job?.status === "pausing" || job?.status === "stopping";
}

function duration(seconds: number | null | undefined, round: (seconds: number) => number) {
    if (seconds == null) return "—";
    const whole = round(seconds);
    const hours = Math.floor(whole / 3600);
    const minutes = Math.floor(whole / 60) % 60;
    const remainder = whole % 60;
    if (hours) return `${hours}h ${minutes}m`;
    return minutes ? `${minutes}m ${remainder}s` : `${remainder}s`;
}

function CoverageChart({ coverage }: { coverage: LocalEmbeddingCoverage }) {
    const indexed = coverage.years.reduce((sum, row) => sum + row.indexed, 0);
    const total = coverage.years.reduce((sum, row) => sum + row.total, 0);
    const max = Math.max(1, ...coverage.years.map((row) => row.total));

    return (
        <section aria-labelledby="embedding-coverage" className="min-w-0 space-y-4 border-b pb-6">
            <div className="flex flex-wrap items-baseline justify-between gap-2">
                <h3 id="embedding-coverage" className="font-semibold">Coverage by conversation year</h3>
                <p className="text-sm tabular-nums"><strong>{number.format(indexed)}</strong> / {number.format(total)} messages indexed</p>
            </div>
            {total === 0 ? <p className="text-sm text-muted-foreground">No visible messages with text to index yet.</p> : (
                <>
                    <div className="flex gap-4 text-xs text-muted-foreground" aria-hidden="true">
                        <span><span className="mr-1.5 inline-block size-2 bg-emerald-600 dark:bg-emerald-400" />Indexed</span>
                        <span><span className="mr-1.5 inline-block size-2 bg-muted-foreground/30" />Remaining</span>
                    </div>
                    <div className="max-h-64 space-y-1.5 overflow-y-auto pr-2">
                        {coverage.years.map((row) => (
                            <div key={row.year ?? "unknown"} className="grid grid-cols-[4rem_1fr_auto] items-center gap-2 text-xs tabular-nums">
                                <span>{row.year ?? "Unknown"}</span>
                                <div className="flex h-2 min-w-0" aria-hidden="true">
                                    <div className="bg-emerald-600 dark:bg-emerald-400" style={{ width: `${row.indexed / max * 100}%` }} />
                                    <div className="bg-muted-foreground/30" style={{ width: `${(row.total - row.indexed) / max * 100}%` }} />
                                </div>
                                <span>{number.format(row.indexed)} / {number.format(row.total)}</span>
                            </div>
                        ))}
                    </div>
                </>
            )}
        </section>
    );
}

function BatchQueue({ job }: { job: LocalEmbeddingJob }) {
    const total = job.batches + job.queued_batches;
    if (!total) return null;
    const blocks = Math.min(72, total);
    return (
        <div className="space-y-2">
            <p className="text-xs text-muted-foreground">
                {number.format(job.batches)} {job.batches === 1 ? "batch" : "batches"} saved · {number.format(job.queued_batches)} remaining
                {total > blocks ? " · grouped to fit" : ""}
            </p>
            <ul aria-label="Batch status key" className="flex flex-wrap gap-x-4 gap-y-1 text-xs">
                {Object.entries(batchStates).map(([state, { label, color }]) => (
                    <li key={state} className="flex items-center gap-1.5">
                        <span aria-hidden="true" className={`size-2.5 rounded-[2px] ${color}`} />
                        {label}
                    </li>
                ))}
            </ul>
            <p className="text-xs text-muted-foreground">Hover a square for its chunk details.</p>
            <ol aria-label="Embedding batch queue" className="flex flex-wrap gap-[3px] rounded-sm bg-muted/40 p-2">
                {Array.from({ length: blocks }, (_, index) => {
                    const first = Math.floor(index * total / blocks) + 1;
                    const last = Math.floor((index + 1) * total / blocks);
                    const next = job.batches + 1;
                    const isNext = first <= next && next <= last;
                    const state = last <= job.batches ? "done"
                        : isNext && job.status === "error" ? "failed"
                        : isNext && isWorking(job) ? "running" : "waiting";
                    const label = first === last ? `Batch ${first}` : `Batches ${first}–${last}`;
                    const done = Math.max(0, Math.min(last, job.batches) - first + 1);
                    const details = `${label} · ${batchStates[state].label}`
                        + (first !== last ? ` · ${done} of ${last - first + 1} saved` : "")
                        + (first !== last && (state === "running" || state === "failed") ? ` · Batch ${next}` : "")
                        + (state === "failed" && job.error ? ` · ${job.error}` : "");
                    return (
                        <li key={first} title={details}
                            className={`size-2.5 rounded-[2px] ${batchStates[state].color} ${state === "running" ? "motion-safe:animate-pulse" : ""}`}>
                            <span className="sr-only">{details}</span>
                        </li>
                    );
                })}
            </ol>
        </div>
    );
}

export function LocalEmbeddingSettings({ model }: { model: string }) {
    const [rebuild, setRebuild] = useState(false);
    const client = useQueryClient();
    const settings = useUpdateSettings();
    const models = useQuery({ queryKey: modelsKey, queryFn: () => api.getLocalEmbeddingModels(), retry: false });
    const queue = useQuery({
        queryKey: jobKey, queryFn: () => api.getLocalEmbeddingJob(),
        refetchInterval: (query) => isWorking(query.state.data?.job) ? 1500 : 5000,
    });
    const job = queue.data?.job;
    const available = models.data?.models.includes(model) ?? false;
    const working = isWorking(job);
    const previousWorking = useRef(false);
    useEffect(() => {
        if (previousWorking.current && !working) {
            void client.invalidateQueries({ queryKey: queryKeys.search.all });
        }
        previousWorking.current = working;
    }, [client, working]);
    const canStart = available && queue.isSuccess && !working && job?.status !== "paused";
    const coverage = useQuery({
        queryKey: [...coverageKey, model],
        queryFn: () => api.getLocalEmbeddingCoverage(), enabled: available, retry: false,
    });
    const lastCoverageProgress = useRef({ run: job?.run_id, completed: job?.completed });
    const run = job?.run_id;
    const completed = job?.completed;
    const jobModel = job?.model;
    useEffect(() => {
        const previous = lastCoverageProgress.current;
        lastCoverageProgress.current = { run, completed };
        if (jobModel === model && (run !== previous.run || completed !== previous.completed)) {
            void client.invalidateQueries({ queryKey: [...coverageKey, model], exact: true });
        }
    }, [client, run, completed, jobModel, model]);
    const command = useMutation({
        mutationFn: (action: "start" | "pause" | "resume" | "stop") => {
            if (action === "start") return api.startLocalEmbeddingJob(rebuild);
            if (!job) throw new Error("No current job to control.");
            return api.controlLocalEmbeddingJob(job.run_id, action);
        },
        onSuccess: (result) => {
            client.setQueryData(jobKey, result);
            void client.invalidateQueries({ queryKey: jobKey });
            void client.invalidateQueries({ queryKey: queryKeys.search.all });
        },
    });

    return (
        <section aria-label="Local Ollama embeddings" className="space-y-6 rounded-lg border bg-card p-4 sm:p-6">
            <header className="flex flex-wrap items-start justify-between gap-3">
                <div>
                    <p className="text-xs font-semibold uppercase tracking-widest text-muted-foreground">Local index</p>
                    <h2 className="text-2xl font-semibold tracking-tight">Embedding queue</h2>
                </div>
                <span className="rounded-full border px-2.5 py-1 text-xs font-medium">Ollama · On device</span>
            </header>

            <div className="space-y-3 border-b pb-5">
                <div className="flex flex-wrap items-end gap-2">
                    <div className="min-w-0 space-y-1">
                        <label htmlFor="ollama-model" className="block text-sm font-medium">Local embedding model</label>
                        <select id="ollama-model" value={model} disabled={settings.isPending || working || job?.status === "paused"}
                            onChange={(event) => settings.mutate({ ollama_model: event.target.value })}
                            className="h-9 max-w-full rounded-md border bg-background px-3 text-sm">
                            {!available && <option value={model}>{model}</option>}
                            {models.data?.models.map((name) => <option key={name}>{name}</option>)}
                        </select>
                    </div>
                    <Button type="button" variant="outline" disabled={models.isFetching}
                        onClick={() => { void models.refetch(); void client.invalidateQueries({ queryKey: coverageKey }); }}>
                        Refresh models
                    </Button>
                </div>
                <p className="text-sm text-muted-foreground">Only installed local models are listed. Indexes are kept separately for each model revision.</p>
                {models.isError && <p role="alert" className="text-sm text-destructive">{models.error.message}</p>}
                {models.isSuccess && !available && <p role="status" className="text-sm text-muted-foreground">Install the selected model in Ollama, or choose another available model.</p>}
                {settings.isError && <p role="alert" className="text-sm text-destructive">{settings.error.message}</p>}
            </div>

            {coverage.data && <CoverageChart coverage={coverage.data} />}
            {coverage.isError && <p role="alert" className="text-sm text-destructive">{coverage.error.message}</p>}

            <section aria-labelledby="embedding-job" className="space-y-4">
                <div className="flex items-baseline justify-between gap-3">
                    <h3 id="embedding-job" className="font-semibold">Current job</h3>
                    <span role="status" className="rounded-full border px-2.5 py-1 text-xs">{job ? labels[job.status] : "Idle"}</span>
                </div>
                {queue.isError && <p role="alert" className="text-sm text-destructive">{queue.error.message}</p>}
                {job ? (
                    <div className="space-y-3">
                        <p className="text-sm text-muted-foreground">{job.model} · {job.rebuild ? "Full rerun" : "New messages only"}</p>
                        <progress aria-label="Job progress" className="h-2 w-full accent-emerald-600" max={Math.max(1, job.total)} value={job.total ? job.completed : Number(job.status === "complete")} />
                        <p className="text-sm tabular-nums">{number.format(job.completed)} / {number.format(job.total)} messages saved</p>
                        <dl className="grid grid-cols-2 gap-x-4 gap-y-2 border-y py-3 text-sm sm:grid-cols-3">
                            <div>
                                <dt className="text-xs text-muted-foreground">Avg. throughput</dt>
                                <dd className="font-medium tabular-nums">{job.messages_per_second == null ? "—" : `${rateNumber.format(job.messages_per_second)} messages/s`}</dd>
                            </div>
                            <div>
                                <dt className="text-xs text-muted-foreground">Estimated time left</dt>
                                <dd className="font-medium tabular-nums">{duration(job.eta_seconds, Math.ceil)}</dd>
                            </div>
                            <div>
                                <dt className="text-xs text-muted-foreground">Active time elapsed</dt>
                                <dd className="font-medium tabular-nums">{duration(job.elapsed_seconds, Math.floor)}</dd>
                            </div>
                        </dl>
                        {job.timing_partial && <p className="text-xs text-muted-foreground">Earlier batches did not record timing.</p>}
                        <BatchQueue job={job} />
                        {job.error && <p role="alert" className="text-sm text-destructive">{job.error}</p>}
                    </div>
                ) : !queue.isError && <p className="text-sm text-muted-foreground">Start indexing to make this model available for semantic search.</p>}

                <div className="flex flex-wrap items-center gap-2">
                    {job?.status === "running" && <Button variant="outline" disabled={command.isPending} onClick={() => command.mutate("pause")}>Pause after batch</Button>}
                    {(job?.status === "running" || job?.status === "pausing" || job?.status === "paused") && (
                        <Button variant="destructive" disabled={command.isPending} onClick={() => command.mutate("stop")}>Stop job</Button>
                    )}
                    {(job?.status === "paused" || job?.status === "stopped" || job?.status === "error") && (
                        <Button disabled={command.isPending} onClick={() => command.mutate("resume")}>
                            {job.status === "paused" ? "Resume job" : "Restart unfinished job"}
                        </Button>
                    )}
                    {!working && job?.status !== "paused" && (
                        <>
                            <Button variant={job?.status === "stopped" || job?.status === "error" ? "outline" : "default"}
                                disabled={!canStart || command.isPending || settings.isPending} onClick={() => command.mutate("start")}>
                                {rebuild ? "Rerun all messages" : "Index new messages"}
                            </Button>
                            <label className="flex items-center gap-2 px-1 text-sm">
                                <input type="checkbox" checked={rebuild} onChange={(event) => setRebuild(event.target.checked)} disabled={command.isPending} />
                                Include previously indexed messages
                            </label>
                        </>
                    )}
                </div>
                {command.isError && <p role="alert" className="text-sm text-destructive">{command.error.message}</p>}
                <p className="text-xs text-muted-foreground">Each batch is saved before the next starts. Restart picks up from the last saved batch.</p>
            </section>
        </section>
    );
}
