import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { LocalEmbeddingSettings } from "@/components/settings/LocalEmbeddingSettings";
import { api } from "@/services/api";
import type { LocalEmbeddingJob } from "@/types";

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
            batches: 1, queued_batches: 1, rebuild, error: null }),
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

    fireEvent.click(screen.getByRole("button", { name: "Pause after batch" }));
    expect(await screen.findByRole("button", { name: "Resume job" })).toBeEnabled();
    fireEvent.click(screen.getByRole("button", { name: "Stop job" }));
    fireEvent.click(await screen.findByRole("button", { name: "Restart unfinished job" }));
    await waitFor(() => expect(api.controlLocalEmbeddingJob).toHaveBeenLastCalledWith("job-1", "resume"));
});
