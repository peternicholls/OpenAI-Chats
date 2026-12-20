"use client";

import { Suspense, useEffect, useState, useSyncExternalStore } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { format, isValid, parseISO, startOfMonth, startOfWeek } from "date-fns";
import { ArrowLeft, CalendarDays } from "lucide-react";
import { DateBrowseCalendar, DateBrowsePeriodNav, DateBrowseRangeFilter, DateBrowseResults } from "@/components/search";
import { useDateBrowseCalendar, useDateBrowseDay, useUnknownDateBrowse } from "@/hooks/useDateBrowse";
import { Button } from "@/components/ui/button";
import type { CalendarPeriodUnit, DateBrowseRange } from "@/types";
import {
    getBrowseDestinationLabel,
    readRememberedBrowseLocation,
    rememberBrowseLocation,
    sanitizeReturnTo,
} from "@/lib/dateBrowseNavigation";

function readDate(value: string | null): string | undefined {
    if (!value || !/^\d{4}-\d{2}-\d{2}$/.test(value) || value.startsWith("0000")) return;
    if (isValid(parseISO(value))) return value;
}

function startFor(unit: CalendarPeriodUnit, date: Date) {
    return format(unit === "week" ? startOfWeek(date) : startOfMonth(date), "yyyy-MM-dd");
}

function subscribeToStorageChange(listener: () => void) {
    window.addEventListener("storage", listener);
    return () => window.removeEventListener("storage", listener);
}

const getServerBrowseLocation = () => null;

function DateBrowseContent() {
    const searchParams = useSearchParams();
    const [today] = useState(() => new Date());
    const [dayOffset, setDayOffset] = useState(0);
    const [unknownOffset, setUnknownOffset] = useState(0);
    const requestedReturnTo = sanitizeReturnTo(searchParams.get("returnTo"));
    const rememberedReturnTo = useSyncExternalStore(subscribeToStorageChange, readRememberedBrowseLocation, getServerBrowseLocation);
    const returnTo = requestedReturnTo ?? rememberedReturnTo ?? "/";
    const periodUnit = searchParams.get("view") === "week" ? "week" : "month";
    const periodStart = readDate(searchParams.get("period")) ?? startFor(periodUnit, today);
    const rangeStart = readDate(searchParams.get("from"));
    const rangeEnd = readDate(searchParams.get("to"));
    const range = rangeStart && rangeEnd && rangeStart > rangeEnd ? {} : { rangeStart, rangeEnd };
    const rangeActive = !!(range.rangeStart || range.rangeEnd);

    useEffect(() => {
        if (requestedReturnTo) {
            rememberBrowseLocation(requestedReturnTo);
        }
    }, [requestedReturnTo]);

    const calendarQuery = useDateBrowseCalendar({
        periodUnit,
        periodStart,
        ...range,
    });

    const requestedDay = searchParams.get("day");
    const selectedDate = requestedDay === null
        ? calendarQuery.data?.days.find((day) => day.has_conversations)?.date
        : calendarQuery.data?.days.find((day) => day.date === requestedDay && (!rangeActive || day.is_in_range))?.date;
    const dayQuery = useDateBrowseDay({
        date: selectedDate || "",
        enabled: !!selectedDate,
        offset: dayOffset,
        ...range,
    });

    const unknownQuery = useUnknownDateBrowse({ limit: 10, offset: unknownOffset });

    function updateLocation(changes: Record<string, string | undefined>) {
        const url = new URL(window.location.href);
        Object.entries(changes).forEach(([key, value]) => {
            if (value) url.searchParams.set(key, value);
            else url.searchParams.delete(key);
        });
        setDayOffset(0);
        window.history.replaceState(null, "", url);
    }

    function applyRange(next: DateBrowseRange) {
        const excluded = selectedDate && (
            (next.rangeStart && selectedDate < next.rangeStart) ||
            (next.rangeEnd && selectedDate > next.rangeEnd)
        );
        const visibleEnd = calendarQuery.data?.period_end;
        const anchor = next.rangeStart && visibleEnd && next.rangeStart > visibleEnd ? next.rangeStart
            : next.rangeEnd && next.rangeEnd < periodStart ? next.rangeEnd : undefined;
        updateLocation({
            from: next.rangeStart, to: next.rangeEnd,
            day: excluded || anchor ? "none" : selectedDate ?? "none",
            period: anchor ? startFor(periodUnit, parseISO(anchor)) : periodStart,
        });
    }

    const emptyRange = rangeActive && calendarQuery.data &&
        !calendarQuery.data.days.some((day) => day.has_conversations);

    const shownStart = calendarQuery.data?.period_start ?? periodStart;
    const periodLabel = format(parseISO(shownStart), periodUnit === "month" ? "MMMM yyyy" : "'Week of' MMMM d, yyyy");
    const returnLabel = getBrowseDestinationLabel(returnTo);

    return (
        <div className="mx-auto flex max-w-6xl flex-col gap-6">
            <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
                <div className="flex items-center gap-3">
                    <div className="rounded-full bg-primary/10 p-3 text-primary">
                        <CalendarDays className="h-6 w-6" />
                    </div>
                    <div>
                        <h1 className="text-2xl font-bold">Browse by Date</h1>
                        <p className="text-sm text-muted-foreground">
                            Explore conversations by initiated date without relying on keywords.
                        </p>
                    </div>
                </div>
                <Button asChild variant="outline" className="w-full sm:w-auto">
                    <Link href={returnTo}>
                        <ArrowLeft className="h-4 w-4" />
                        {`Back to ${returnLabel}`}
                    </Link>
                </Button>
            </div>

            <DateBrowseRangeFilter key={`${range.rangeStart ?? ""}/${range.rangeEnd ?? ""}`} range={range} onChange={applyRange} />

            <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.1fr)]">
                <div className="space-y-3">
                    <DateBrowsePeriodNav unit={periodUnit}
                        previous={calendarQuery.data?.previous_period_start}
                        next={calendarQuery.data?.next_period_start}
                        onNavigate={(start) => updateLocation({ period: start, day: "none" })}
                        onUnitChange={(unit) => {
                            if (unit === periodUnit) return;
                            updateLocation({ view: unit, period: startFor(unit, parseISO(selectedDate ?? shownStart)), day: selectedDate ?? "none" });
                        }} />
                    {emptyRange && (
                        <div role="status" className="mb-3 flex flex-wrap items-center gap-2 text-sm">
                            No conversations in this range for the visible period.
                            <Button variant="outline" size="sm" onClick={() => applyRange({})}>Clear date range</Button>
                        </div>
                    )}
                    {calendarQuery.isError ? (
                        <div className="rounded-xl border bg-card p-6 text-sm text-destructive shadow-sm">
                            Failed to load the date-browsing calendar.
                            <Button variant="outline" size="sm" onClick={() => { void calendarQuery.refetch(); }}>Retry calendar</Button>
                        </div>
                    ) : calendarQuery.data ? (
                        <DateBrowseCalendar
                            periodLabel={periodLabel}
                            periodStart={calendarQuery.data.period_start}
                            days={calendarQuery.data.days}
                            selectedDate={selectedDate}
                            rangeActive={rangeActive}
                            onSelectDate={(day) => updateLocation({ day })}
                        />
                    ) : (
                        <div className="rounded-xl border bg-card p-6 text-sm text-muted-foreground shadow-sm">
                            Loading calendar...
                        </div>
                    )}
                </div>

                <DateBrowseResults
                    selectedDate={selectedDate}
                    dayResult={dayQuery.data}
                    unknownGroup={unknownQuery.data}
                    isDayLoading={dayQuery.isLoading || (dayQuery.isError && dayQuery.isFetching)}
                    isUnknownLoading={unknownQuery.isLoading || (unknownQuery.isError && unknownQuery.isFetching)}
                    onRetryDay={dayQuery.isError ? () => { void dayQuery.refetch(); } : undefined}
                    onRetryUnknown={unknownQuery.isError ? () => { void unknownQuery.refetch(); } : undefined}
                    onDayPage={setDayOffset}
                    onUnknownPage={setUnknownOffset}
                />
            </div>
        </div>
    );
}

export default function DateBrowsePage() {
    return (
        <Suspense
            fallback={
                <div className="rounded-xl border bg-card p-6 text-sm text-muted-foreground shadow-sm">
                    Loading date browsing...
                </div>
            }
        >
            <DateBrowseContent />
        </Suspense>
    );
}