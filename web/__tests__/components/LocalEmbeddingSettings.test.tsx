import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { act, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { LocalEmbeddingSettings } from "@/components/settings/LocalEmbeddingSettings";
import { api } from "@/services/api";
import type { LocalEmbeddingCoverage, LocalEmbeddingJob } from "@/types";

vi.mock("@/services/api", () => ({ api: {
    getLocalEmbeddingModels: vi.fn(), getLocalEmbeddingCoverage: vi.fn(),
    getLocalEmbeddingJob: vi.fn(), startLocalEmbeddingJob: vi.fn(),
    controlLocalEmbeddingJob: vi.fn(),
} }));

it("shows real coverage and offers the controls for each queue state", async () => {
    const model = "nomic-embed-text:latest";
    let job: LocalEmbeddingJob | null = null;
    vi.mocked(api.getLocalEmbeddingModels).mockResolvedValue({ models: [model] });
    vi.mocked(api.getLocalEmbeddingCoverage).mockResolvedValue({
        model, years: [{ year: "2026", indexed: 32, total: 64 }],
    });

    vi.mocked(api.getLocalEmbeddingJob).mockImplementation(async () => ({ job }));
    vi.mocked(api.startLocalEmbeddingJob).mockImplementation(async (rebuild) => ({
        job: (job = { run_id: "job-1", model, status: "running", total: 64, completed: 32,
            batches: 1, queued_batches: 1, rebuild, error: null,
            elapsed_seconds: 80, messages_per_second: 0.4, eta_seconds: 100 }),
    }));
    vi.mocked(api.controlLocalEmbeddingJob).mockImplementation(async (_, action) => {
        if (!job) throw new Error("Expected a job");
        job = { ...job, status: action === "pause" ? "paused" : action === "stop" ? "stopped" : "running" };
        return { job };
    });

    render(<QueryClientProvider client={new QueryClient()}><LocalEmbeddingSettings model={model} /></QueryClientProvider>);
    expect(await screen.findByText("2026")).toBeVisible();
    fireEvent.click(screen.getByLabelText("Include previously indexed messages"));
    fireEvent.click(screen.getByRole("button", { name: "Rerun all messages" }));
    expect(await screen.findByText("1 batch saved · 1 remaining")).toBeVisible();
    expect(api.startLocalEmbeddingJob).toHaveBeenCalledWith(true);
    const key = within(screen.getByRole("list", { name: "Batch status key" }));
    for (const label of ["Batch done", "Running now", "Waiting", "Has failed messages"]) {
        expect(key.getByText(label)).toBeVisible();
    }
    expect(screen.getByTitle("Batch 1 · Batch done")).toHaveClass("bg-emerald-600");
    expect(screen.getByTitle("Batch 2 · Running now")).toHaveClass("bg-blue-600", "motion-safe:animate-pulse");
    expect(screen.getByText("0.4 messages/s")).toBeVisible();
    expect(screen.getByText("1m 40s")).toBeVisible();
    expect(screen.getByText("1m 20s")).toBeVisible();

    fireEvent.click(screen.getByRole("button", { name: "Pause after batch" }));
    expect(await screen.findByRole("button", { name: "Resume job" })).toBeEnabled();
    fireEvent.click(screen.getByRole("button", { name: "Stop job" }));
    fireEvent.click(await screen.findByRole("button", { name: "Restart unfinished job" }));
    await waitFor(() => expect(api.controlLocalEmbeddingJob).toHaveBeenLastCalledWith("job-1", "resume"));
});

it("keeps the same coverage chart mounted while a completed batch refreshes its numbers", async () => {
    const model = "nomic-embed-text:latest";
    const job: LocalEmbeddingJob = {
        run_id: "coverage-1", model, status: "running", total: 96, completed: 32,
        batches: 1, queued_batches: 2, rebuild: false, error: null,
    };
    const first = { model, years: [{ year: "2026", indexed: 32, total: 96 }] };
    let finishRefresh: (value: LocalEmbeddingCoverage) => void = () => {};
    const refresh = new Promise<LocalEmbeddingCoverage>((resolve) => { finishRefresh = resolve; });
    vi.mocked(api.getLocalEmbeddingModels).mockResolvedValue({ models: [model] });
    vi.mocked(api.getLocalEmbeddingJob).mockResolvedValue({ job });
    vi.mocked(api.getLocalEmbeddingCoverage).mockReset()
        .mockResolvedValueOnce(first).mockReturnValue(refresh);

    const client = new QueryClient();
    client.setQueryData(["local-embeddings", "job"], { job });
    render(<QueryClientProvider client={client}><LocalEmbeddingSettings model={model} /></QueryClientProvider>);
    const chart = await screen.findByRole("region", { name: "Coverage by conversation year" });
    expect(screen.getByTitle("Batch 3 · Waiting")).toHaveClass("bg-muted-foreground/30");

    await act(async () => {
        client.setQueryData(["local-embeddings", "job"], {
            job: { ...job, completed: 64, batches: 2, queued_batches: 1 },
        });
    });
    await waitFor(() => expect(api.getLocalEmbeddingCoverage).toHaveBeenCalledTimes(2));
    expect(screen.getByRole("region", { name: "Coverage by conversation year" })).toBe(chart);
    expect(chart).toHaveTextContent("32 / 96");

    await act(async () => { finishRefresh({ ...first, years: [{ year: "2026", indexed: 64, total: 96 }] }); });
    await waitFor(() => expect(chart).toHaveTextContent("64 / 96"));
    expect(screen.getByRole("region", { name: "Coverage by conversation year" })).toBe(chart);

    await act(async () => {
        client.setQueryData(["local-embeddings", "job"], { job: {
            ...job, status: "error", completed: 64, batches: 2, queued_batches: 1, error: "Ollama timed out",
        } });
    });
    const failed = await screen.findByTitle("Batch 3 · Has failed messages · Ollama timed out");
    expect(failed).toHaveClass("border-red-600");
    expect(failed).not.toHaveClass("motion-safe:animate-pulse");
});
