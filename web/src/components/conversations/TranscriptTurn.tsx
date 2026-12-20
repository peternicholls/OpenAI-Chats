import type { ReactNode } from "react";
import type { Message } from "@/types";
import { TurnActions } from "./TurnActions";

const labels = { user: "You", assistant: "Assistant", system: "System", tool: "Tool" };

const surfaces = {
    user: "rounded-3xl bg-muted px-5 py-3",
    assistant: "text-foreground",
    system: "rounded-lg bg-yellow-50/60 p-3 dark:bg-yellow-950/10",
    tool: "rounded-lg bg-violet-50/60 p-3 dark:bg-violet-950/10",
};

interface TranscriptTurnProps {
    role: Message["role"];
    timestamp: number | null;
    text: string;
    children: ReactNode;
}

export function TranscriptTurn({ role, timestamp, text, children }: TranscriptTurnProps) {
    const user = role === "user";
    const date = timestamp == null ? null : new Date(timestamp * 1000);

    return (
        <article
            aria-label={labels[role]}
            data-testid="message"
            className={user ? "min-w-0 max-w-[92%] self-end sm:max-w-[80%]" : "min-w-0"}
        >
            <div className={surfaces[role]}>
                {(role === "system" || role === "tool") && (
                    <div className="mb-2 text-sm font-semibold">{labels[role]}</div>
                )}
                {children}
            </div>
            <div className={`mt-1 flex items-center gap-2 ${user ? "justify-end" : "flex-row-reverse justify-end"}`}>
                {date && (
                    <time className="text-xs text-muted-foreground" dateTime={date.toISOString()}>
                        {date.toLocaleTimeString("en-US", { hour: "2-digit", minute: "2-digit" })}
                    </time>
                )}
                <TurnActions text={text} />
            </div>
        </article>
    );
}
