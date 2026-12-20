import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it } from "vitest";
import { ArchivedChecklist } from "@/components/conversations/ArchivedChecklist";
import { TranscriptLayout } from "@/components/conversations/TranscriptLayout";

it("previews choices locally without enabling submission", () => {
    render(
        <ArchivedChecklist
            model={{
                kind: "checklist",
                title: "Example",
                caption: "Review",
                source: "",
                selection_source: "reply",
                items: [{ id: "T1", label: "Example task", selection: "Dismiss" }],
            }}
        />,
    );
    const done = screen.getByRole("checkbox", { name: /Done T1/ });
    const dismiss = screen.getByRole("checkbox", { name: /Dismiss T1/ });
    expect(dismiss).toBeChecked();
    fireEvent.click(done);
    expect(dismiss).not.toBeChecked();
    expect(screen.getByText("1 completed · 0 dismissed · 0 remaining")).toBeVisible();
    expect(screen.getByRole("button", { name: /Submit changes/ })).toBeDisabled();
    fireEvent.click(screen.getByRole("button", { name: "Reset" }));
    expect(done).not.toBeChecked();
    expect(screen.getByText("0 completed · 0 dismissed · 1 remaining")).toBeVisible();
});

it("keeps standalone actions disabled", () => {
    render(
        <TranscriptLayout
            node={{ kind: "button", variant: "outline", children: [{ kind: "markdown", text: "Done" }] }}
        />,
    );
    expect(screen.getByRole("button", { name: "Done" })).toBeDisabled();
});
