import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { ConversationSource } from "@/components/conversations/ConversationSource";
import { TooltipProvider } from "@/components/ui/tooltip";
import { api } from "@/services/api";

afterEach(() => vi.restoreAllMocks());

it("shows the projection diagnostic and reads an alternate from its displayed revision", async () => {
    vi.spyOn(api, "getConversationSource").mockResolvedValue({
        conversation_id: "chat",
        revision: "revision-one",
        revisions: ["revision-one"],
        current_node: "main",
        selected_node_ids: ["main"],
        diagnostics: [],
        nodes: [
            { id: "main", parent_id: null, has_message: true, on_selected_path: true },
            { id: "alternate", parent_id: "main", has_message: true, on_selected_path: false },
        ],
    });
    const viewNode = vi.spyOn(api, "getConversationSourceNode").mockResolvedValue({
        revision: "revision-one",
        node: { id: "alternate", parent_id: "main", has_message: true, on_selected_path: false },
        message: {
            id: "alternate", role: "assistant", content: "Alternate body", create_time: null,
            attachments: [], segments: [
                { kind: "markdown", text: "Alternate body", attachment_index: null, fallback_label: null },
                { kind: "fallback", text: '{"future":true}', fallback_label: "Archived content (widget)", attachment_index: null },
            ],
        },
    });
    const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(<QueryClientProvider client={client}><TooltipProvider>
        <ConversationSource id="chat" revision="revision-one" diagnostics={["cycle"]} />
    </TooltipProvider></QueryClientProvider>);
    expect(screen.getByText(/parent links contain a cycle/i)).toBeInTheDocument();
    expect(viewNode).not.toHaveBeenCalled();
    fireEvent.click(screen.getByRole("button", { name: "Source branches" }));
    fireEvent.click(await screen.findByRole("button", { name: /alternate.*parent main/i }));
    expect(await screen.findByText("Alternate body")).toBeInTheDocument();
    expect(screen.getByText("Archived content (widget)")).toBeInTheDocument();
    expect(viewNode).toHaveBeenCalledWith("chat", "revision-one", "alternate");
});

it("renders preserved image, unknown content and missing file in order with citation states", async () => {
    const { MessageBubble } = await import("@/components/conversations/MessageBubble");
    const image = {
        type: "image" as const, filename: "Original.png", url: "/api/media/source?asset_id=one",
        original_name: "Original.png", mime_type: "image/png", width: null, height: null,
        size_bytes: 20, found: true,
    };
    render(<TooltipProvider><MessageBubble message={{
        id: "mixed", role: "user", create_time: null, content: null,
        attachments: [image, { ...image, type: "file", url: null, found: false, filename: "Missing.pdf",
            reason: "File bytes are absent from this export." }],
        citations: [
            { source_type: "webpage", label: "Supported source", state: "available", url: "https://example.com/" },
            { source_type: "file", label: "Missing citation", state: "missing", url: null },
        ],
        segments: [
            { kind: "attachment", text: null, attachment_index: 0, fallback_label: null },
            { kind: "fallback", text: "{\"future\":true}", attachment_index: null, fallback_label: "Archived content" },
            { kind: "attachment", text: null, attachment_index: 1, fallback_label: null },
        ],
    }} /></TooltipProvider>);
    const renderedImage = screen.getByRole("button", { name: /open image.*original.png/i });
    const fallback = screen.getByText("Archived content");
    const missing = screen.getByText("File bytes are absent from this export.");
    expect(renderedImage.compareDocumentPosition(fallback)).toBe(Node.DOCUMENT_POSITION_FOLLOWING);
    expect(fallback.compareDocumentPosition(missing)).toBe(Node.DOCUMENT_POSITION_FOLLOWING);
    expect(screen.getByRole("link", { name: "Supported source" })).toHaveAttribute("href", "https://example.com/");
    expect(screen.getByText(/Missing citation/)).toBeInTheDocument();
});

it("allows inspection of a saved-path node from a historical revision", async () => {
    const graph = vi.spyOn(api, "getConversationSource").mockImplementation(async (_id, revision) => ({
        conversation_id: "chat",
        revision: revision ?? "current",
        revisions: ["current", "older"],
        current_node: "saved",
        selected_node_ids: ["saved"],
        diagnostics: [],
        nodes: [{ id: "saved", parent_id: null, has_message: true, on_selected_path: true }],
    }));
    const node = vi.spyOn(api, "getConversationSourceNode").mockResolvedValue({
        revision: "older",
        node: { id: "saved", parent_id: null, has_message: true, on_selected_path: true },
        message: { id: "saved", role: "assistant", create_time: null, content: "Historical text", attachments: [] },
    });
    const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(<QueryClientProvider client={client}><TooltipProvider>
        <ConversationSource id="chat" revision="current" />
    </TooltipProvider></QueryClientProvider>);
    fireEvent.click(screen.getByRole("button", { name: "Source branches" }));
    const revision = await screen.findByLabelText("Source revision");
    expect(screen.queryByRole("button", { name: /saved.*root node/i })).not.toBeInTheDocument();
    fireEvent.change(revision, { target: { value: "older" } });
    fireEvent.click(await screen.findByRole("button", { name: /saved.*root node/i }));
    expect(await screen.findByText("Historical text")).toBeInTheDocument();
    expect(graph).toHaveBeenCalledWith("chat", "older");
    expect(node).toHaveBeenCalledWith("chat", "older", "saved");
});
