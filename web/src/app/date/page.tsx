"use client";

import { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { format, parseISO, startOfMonth } from "date-fns";
import { ArrowLeft, CalendarDays } from "lucide-react";
import { DateBrowseCalendar, DateBrowseResults } from "@/components/search";
import { useDateBrowseCalendar, useDateBrowseDay, useUnknownDateBrowse } from "@/hooks/useDateBrowse";
import { Button } from "@/components/ui/button";
import {
    getBrowseDestinationLabel,
    readRememberedBrowseLocation,
    rememberBrowseLocation,
    sanitizeReturnTo,
} from "@/lib/dateBrowseNavigation";

function DateBrowseContent() {
    const searchParams = useSearchParams();
    const [periodStart] = useState(() => format(startOfMonth(new Date()), "yyyy-MM-dd"));
    const [selectedDate, setSelectedDate] = useState<string | undefined>(undefined);
    const [returnTo, setReturnTo] = useState<string>("/");

    useEffect(() => {
        const requestedReturnTo = sanitizeReturnTo(searchParams.get("returnTo"));
        if (requestedReturnTo) {
            rememberBrowseLocation(requestedReturnTo);
            setReturnTo(requestedReturnTo);
            return;
        }

        setReturnTo(readRememberedBrowseLocation() ?? "/");
    }, [searchParams]);

    const calendarQuery = useDateBrowseCalendar({
        periodUnit: "month",
        periodStart,
    });

    const dayQuery = useDateBrowseDay({
        date: selectedDate || "",
        enabled: !!selectedDate,
    });

    const unknownQuery = useUnknownDateBrowse({ limit: 10 });

    useEffect(() => {
        if (selectedDate || !calendarQuery.data) {
            return;
        }

        const firstActiveDay = calendarQuery.data.days.find((day) => day.has_conversations);
        if (firstActiveDay) {
            setSelectedDate(firstActiveDay.date);
        }
    }, [calendarQuery.data, selectedDate]);

    const periodLabel = calendarQuery.data
        ? format(parseISO(calendarQuery.data.period_start), "MMMM yyyy")
        : format(parseISO(periodStart), "MMMM yyyy");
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

            <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.1fr)]">
                <div>
                    {calendarQuery.isError ? (
                        <div className="rounded-xl border bg-card p-6 text-sm text-destructive shadow-sm">
                            Failed to load the date-browsing calendar.
                        </div>
                    ) : calendarQuery.data ? (
                        <DateBrowseCalendar
                            periodLabel={periodLabel}
                            periodStart={calendarQuery.data.period_start}
                            days={calendarQuery.data.days}
                            selectedDate={selectedDate}
                            onSelectDate={setSelectedDate}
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