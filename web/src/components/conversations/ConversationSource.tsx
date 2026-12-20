"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { api } from "@/services/api";
import { Button } from "@/components/ui/button";
import { MessageBubble } from "./MessageBubble";

const diagnosticLabels: Record<string, string> = {
    missing_current_node: "The export has no saved current node.",
    unknown_current_node: "The saved current node is missing from the export.",
    missing_parent: "A parent node is missing from the saved path.",
    invalid_parent: "A parent link in the saved path is invalid.",
    cycle: "The parent links contain a cycle.",
    missing_revision: "The selected source revision is unavailable.",
};

export function ConversationSource({
    id, revision, diagnostics = [],
}: { id: string; revision?: string | null; diagnostics?: string[] }) {
    const [open, setOpen] = useState(false);
    const [selectedRevision, setSelectedRevision] = useState<string>();
    const [nodeId, setNodeId] = useState<string>();
    const current = selectedRevision ?? revision;
    const graph = useQuery({
        queryKey: ["conversation-source", id, current],
        queryFn: () => api.getConversationSource(id, current ?? undefined),
        enabled: open && Boolean(current),
    });
    const node = useQuery({
        queryKey: ["conversation-source-node", id, current, nodeId],
        queryFn: () => api.getConversationSourceNode(id, current!, nodeId!),
        enabled: open && Boolean(current && nodeId),
    });
    const viewingHistoricalRevision = current !== revision;
    const viewingFallback = Boolean(graph.data?.diagnostics.length);
    const branchNodes = graph.data?.nodes.filter((item) =>
        viewingHistoricalRevision || viewingFallback || !item.on_selected_path
    ) ?? [];
    return (
        <>
            {diagnostics.length > 0 && (
                <p role="status" className="rounded-md border px-3 py-2 text-sm text-muted-foreground">
                    {diagnostics.map((code) => diagnosticLabels[code] ?? "The saved path could not be read.").join(" ")}
                    {" "}{revision ? "Showing the exported nodes in time order." : "Showing the archived transcript."}
                </p>
            )}
            {revision && (
                <div className="mb-4 text-sm">
                    <Button type="button" variant="outline" size="sm" aria-expanded={open} onClick={() => setOpen(!open)}>
                        Source branches
                    </Button>
                    {open && (
                        <div className="mt-2 space-y-3 rounded-md border p-3">
                            {graph.isPending && <p role="status">Loading source branches…</p>}
                            {graph.isError && <p role="alert">Source branches could not be loaded.</p>}
                            {graph.data && (
                                <>
                                    <label className="flex flex-wrap items-center gap-2">
                                        Source revision
                                        <select
                                            className="rounded border bg-background p-1"
                                            value={graph.data.revision}
                                            onChange={(event) => {
                                                setSelectedRevision(event.target.value);
                                                setNodeId(undefined);
                                            }}
                                        >
                                            {graph.data.revisions.map((digest) => (
                                                <option key={digest} value={digest}>
                                                    {digest === revision ? "Current · " : ""}{digest.slice(0, 12)}
                                                </option>
                                            ))}
                                        </select>
                                    </label>
                                    {branchNodes.length === 0 && <p>No alternate nodes in this revision.</p>}
                                    <ul className="max-h-56 space-y-1 overflow-y-auto">
                                        {branchNodes.map((item) => (
                                            <li key={item.id}>
                                                <button
                                                    className="rounded px-2 py-1 text-left hover:bg-muted aria-pressed:bg-muted"
                                                    type="button" aria-pressed={nodeId === item.id}
                                                    onClick={() => setNodeId(item.id)}
                                                >
                                                    {item.id} · {item.parent_id ? `Parent ${item.parent_id}` : "Root node"}
                                                    {item.on_selected_path && !viewingFallback ? " · Saved path" : ""}
                                                </button>
                                            </li>
                                        ))}
                                    </ul>
                                </>
                            )}
                            {nodeId && node.isPending && <p role="status">Loading archived node…</p>}
                            {node.isError && <p role="alert">The archived node could not be loaded.</p>}
                            {node.data && (node.data.message
                                ? <MessageBubble message={node.data.message} enableLongPromptTruncation={false} />
                                : <p>Structural node with no message.</p>)}
                        </div>
                    )}
                </div>
            )}
        </>
    );
}
