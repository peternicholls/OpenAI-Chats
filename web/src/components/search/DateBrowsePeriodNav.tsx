"use client";

import { Button } from "@/components/ui/button";
import type { CalendarPeriodUnit } from "@/types";

export function DateBrowsePeriodNav({ unit, previous, next, onNavigate, onUnitChange }: {
    unit: CalendarPeriodUnit;
    previous?: string | null;
    next?: string | null;
    onNavigate: (start: string) => void;
    onUnitChange: (unit: CalendarPeriodUnit) => void;
}) {
    return (
        <nav aria-label="Calendar period" className="flex flex-wrap justify-between gap-2">
            <div className="flex gap-1" role="group" aria-label="Calendar view">
                <Button size="sm" variant={unit === "month" ? "default" : "outline"} aria-pressed={unit === "month"}
                    onClick={() => onUnitChange("month")}>Month</Button>
                <Button size="sm" variant={unit === "week" ? "default" : "outline"} aria-pressed={unit === "week"}
                    onClick={() => onUnitChange("week")}>Week</Button>
            </div>
            <div className="flex gap-1">
                <Button size="sm" variant="outline" disabled={!previous} onClick={() => previous && onNavigate(previous)}>Previous {unit}</Button>
                <Button size="sm" variant="outline" disabled={!next} onClick={() => next && onNavigate(next)}>Next {unit}</Button>
            </div>
        </nav>
    );
}
