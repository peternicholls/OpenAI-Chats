import type { Citation } from "@/types";
import { api } from "@/services/api";

export function CitationList({ citations }: { citations?: Citation[] }) {
    if (!citations?.length) return null;
    return (
        <details className="mt-2 text-sm">
            <summary className="cursor-pointer text-muted-foreground">Sources ({citations.length})</summary>
            <ul className="mt-1 list-disc space-y-1 pl-5">
                {citations.map((citation, index) => {
                    const url = citation.url;
                    const href = citation.state === "available" && url && (
                        /^https?:\/\//i.test(url) || url.startsWith("/api/media/source?")
                    ) ? api.getMediaUrl(url) : null;
                    return (
                        <li key={index} className="wrap-anywhere">
                            {href
                                ? <a href={href} target="_blank" rel="noreferrer" className="text-primary underline">{citation.label}</a>
                                : <span>{citation.label} · {citation.state === "unsupported" ? "Unsupported source" : "Source unavailable"}</span>}
                        </li>
                    );
                })}
            </ul>
        </details>
    );
}
