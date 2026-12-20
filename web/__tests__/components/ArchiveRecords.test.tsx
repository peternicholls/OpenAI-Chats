import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { ArchiveRecords } from "@/components/archive/ArchiveRecords";
import { api } from "@/services/api";

afterEach(() => vi.restoreAllMocks());

it("browses allowlisted corpora, displays provenance and follows the cursor", async () => {
    const request = vi.spyOn(api, "getArchiveRecords").mockImplementation(async (corpus, cursor) => ({
        records: [{
            corpus, source_id: cursor ? "two" : "one", revision: "digest",
            fields: { title: cursor ? "Next record" : "First record" },
            provenance: [{ export_id: "export-id", member: "shared_conversations.json", record_index: 0 }],
        }],
        next_cursor: cursor ? null : "1",
    }));
    const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(<QueryClientProvider client={client}><ArchiveRecords /></QueryClientProvider>);
    await screen.findByText("First record");
    fireEvent.change(screen.getByLabelText("Corpus"), { target: { value: "shared_conversations" } });
    await screen.findByText("First record");
    fireEvent.click(screen.getByText("Export provenance"));
    expect(screen.getByText("shared_conversations.json")).toBeVisible();
    fireEvent.click(screen.getByRole("button", { name: "Next page" }));
    expect(await screen.findByText("Next record")).toBeInTheDocument();
    expect(request).toHaveBeenCalledWith("shared_conversations", "1");
    expect(screen.queryByRole("option", { name: /account/i })).not.toBeInTheDocument();
});
