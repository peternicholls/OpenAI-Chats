"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import type { DateBrowseRange } from "@/types";

export function DateBrowseRangeFilter({ range, onChange }: {
    range: DateBrowseRange;
    onChange: (range: DateBrowseRange) => void;
}) {
    const [start, setStart] = useState(range.rangeStart ?? "");
    const [end, setEnd] = useState(range.rangeEnd ?? "");
    const [showError, setShowError] = useState(false);
    const reversed = !!start && !!end && start > end;

    return (
        <form className="space-y-2" aria-label="Filter by date range" onSubmit={(event) => {
            event.preventDefault();
            setShowError(reversed);
            if (!reversed) onChange({ ...(start && { rangeStart: start }), ...(end && { rangeEnd: end }) });
        }}>
            <div className="flex flex-wrap items-end gap-3">
                <label className="space-y-1 text-sm">
                    <span>Start date</span>
                    <Input type="date" value={start} onChange={(event) => setStart(event.target.value)} />
                </label>
                <label className="space-y-1 text-sm">
                    <span>End date</span>
                    <Input type="date" value={end} onChange={(event) => setEnd(event.target.value)} />
                </label>
                <Button type="submit">Apply range</Button>
                <Button type="button" variant="outline" onClick={() => {
                    setStart("");
                    setEnd("");
                    setShowError(false);
                    onChange({});
                }}>Clear range</Button>
            </div>
            <p className="text-sm text-muted-foreground">Dates are inclusive in your local time. Leave either bound blank for an open range.</p>
            {showError && reversed && <p role="alert" className="text-sm text-destructive">Start date must be on or before end date.</p>}
        </form>
    );
}
