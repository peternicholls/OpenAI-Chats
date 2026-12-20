import { useState } from "react";
import type { ChecklistSegment } from "@/types";
import { Check, Minus } from "lucide-react";

type Choice = ChecklistSegment["items"][number]["selection"];

export function ArchivedChecklist({ model }: { model: ChecklistSegment }) {
    const [choices, setChoices] = useState<Choice[]>(() => model.items.map((item) => item.selection));
    function toggle(index: number, choice: Choice) {
        setChoices((current) => {
            const next = [...current];
            next[index] = next[index] === choice ? null : choice;
            return next;
        });
    }
    const done = choices.filter((value) => value === "Done").length;
    const dismissed = choices.filter((value) => value === "Dismiss").length;
    return (
        <>
            <p className="text-sm text-muted-foreground">{model.caption}</p>
            <div className="overflow-x-auto">
                <table className="w-full border-collapse text-left text-sm" aria-label={model.title}>
                    <thead>
                        <tr className="border-b border-border">
                            <th scope="col" className="py-2 font-medium">
                                Action
                            </th>
                            {["Done", "Dismiss"].map((name) => (
                                <th key={name} scope="col" className="w-16 px-1 py-2 text-center font-medium">
                                    {name}
                                </th>
                            ))}
                        </tr>
                    </thead>
                    <tbody>
                        {model.items.map((item, i) => (
                            <tr key={item.id} className="border-b border-border last:border-0">
                                <th scope="row" className="py-2 pr-2 font-medium wrap-anywhere">
                                    <span
                                        className={
                                            choices[i] ? "text-muted-foreground line-through" : undefined
                                        }
                                    >
                                        {item.label}
                                    </span>
                                    <span className="block text-xs font-normal text-muted-foreground">
                                        {item.id}
                                    </span>
                                </th>
                                {(["Done", "Dismiss"] as const).map((choice) => {
                                    const selected = choices[i] === choice;
                                    const Icon = choice === "Done" ? Check : Minus;
                                    return (
                                        <td key={choice} className="text-center">
                                            <label className="inline-grid size-10 cursor-pointer place-items-center align-middle">
                                                <input
                                                    type="checkbox"
                                                    className="peer sr-only"
                                                    aria-label={`${choice} ${item.id} — ${item.label}`}
                                                    checked={selected}
                                                    onChange={() => toggle(i, choice)}
                                                />
                                                <span className="grid size-[18px] place-items-center rounded-full border border-foreground/45 peer-checked:border-foreground peer-checked:bg-foreground peer-checked:text-background peer-focus-visible:outline-2 peer-focus-visible:outline-offset-2">
                                                    {selected && <Icon size={13} strokeWidth={3} aria-hidden />}
                                                </span>
                                            </label>
                                        </td>
                                    );
                                })}
                            </tr>
                        ))}
                    </tbody>
                </table>
            </div>
            <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-muted-foreground">
                <span aria-live="polite">
                    {done} completed · {dismissed} dismissed · {choices.length - done - dismissed} remaining
                </span>
                <button
                    type="button"
                    className="rounded-full px-3 py-1.5 text-sm text-foreground hover:bg-muted"
                    onClick={() => setChoices(choices.map(() => null))}
                >
                    Reset
                </button>
            </div>
            <button
                type="button"
                disabled
                className="w-full rounded-full bg-muted px-4 py-2 text-sm font-medium text-muted-foreground"
            >
                Submit changes{done + dismissed > 0 ? ` (${done + dismissed})` : ""}
            </button>
            <p className="text-xs text-muted-foreground">
                Archive preview · Changes stay on this page and cannot be submitted.
                {model.selection_source === "reply" ? " Initial selection from the archived reply." : ""}
            </p>
        </>
    );
}
