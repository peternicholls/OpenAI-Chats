import { ChevronDown } from "lucide-react";
import type { ThinkingSegment } from "@/types";

export type ActivityType = ThinkingSegment["activity_type"];

const badge = "inline-flex items-center gap-1 rounded-full bg-muted/60 px-2 py-0.5 text-[11px] font-normal leading-4 text-muted-foreground";

export function ThinkingBlock({ activityType, summary }: {
    activityType: ActivityType;
    summary?: string | null;
}) {
    const text = summary?.trim();
    const search = activityType !== "reasoning";

    return (
        <div data-testid="thinking-block" className="flex flex-wrap items-start gap-1.5">
            {search && <span className={badge}>Searched the web</span>}
            {activityType !== "search" && (text ? (
                <details className="group min-w-0">
                    <summary className={`${badge} cursor-pointer list-none hover:bg-muted focus-visible:ring-2 focus-visible:ring-ring [&::-webkit-details-marker]:hidden`}>
                        Reasoning
                        <ChevronDown aria-hidden="true" className="size-3 group-open:rotate-180" />
                    </summary>
                    <p className="mt-2 border-l pl-3 text-sm leading-relaxed whitespace-pre-wrap text-muted-foreground wrap-anywhere">
                        {text}
                    </p>
                </details>
            ) : (
                <span className={badge}>Reasoning not available</span>
            ))}
        </div>
    );
}
