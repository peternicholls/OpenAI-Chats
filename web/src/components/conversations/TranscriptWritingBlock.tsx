import { useState } from "react";
import { Check, Copy } from "lucide-react";
import { MarkdownRenderer } from "./MarkdownRenderer";

export function TranscriptWritingBlock({ text }: { text: string }) {
    const [copyState, setCopyState] = useState<"idle" | "copied" | "error">("idle");
    async function copyDraft() {
        try {
            await navigator.clipboard.writeText(text);
            setCopyState("copied");
        } catch {
            setCopyState("error");
        }
    }
    return (
        <section aria-label="Archived writing block" className="my-3 overflow-hidden rounded-2xl border border-border bg-muted/40">
            <div className="flex items-center justify-between border-b border-border px-4 py-2">
                <span className="text-xs font-medium text-muted-foreground">Writing block</span>
                <button type="button" onClick={copyDraft} className="inline-flex items-center gap-1.5 rounded-md px-2 py-1 text-xs text-muted-foreground hover:bg-muted hover:text-foreground focus-visible:outline-2" aria-label="Copy writing block">
                    {copyState === "copied" ? <Check className="h-3.5 w-3.5" /> : <Copy className="h-3.5 w-3.5" />}
                    {copyState === "copied" ? "Copied" : "Copy"}
                </button>
            </div>
            <div className="px-4 py-3"><MarkdownRenderer text={text} /></div>
            {copyState === "error" && <p role="status" className="px-4 pb-2 text-xs text-muted-foreground">Copy unavailable. Select the text to copy it.</p>}
        </section>
    );
}
