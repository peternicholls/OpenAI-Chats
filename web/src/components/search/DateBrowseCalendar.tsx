"use client";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import type { CalendarDayBucket } from "@/types";

interface DateBrowseCalendarProps {
    periodLabel: string;
    periodStart: string;
    days: CalendarDayBucket[];
    selectedDate?: string;
    onSelectDate: (date: string) => void;
}

function formatDayLabel(date: string): string {
    return new Date(`${date}T00:00:00`).toLocaleDateString("en-US", {
        month: "long",
        day: "numeric",
        year: "numeric",
    });
}

function dayNumber(date: string): string {
    return date.slice(-2).replace(/^0/, "");
}

export function DateBrowseCalendar({
    periodLabel,
    days,
    selectedDate,
    onSelectDate,
}: DateBrowseCalendarProps) {
    return (
        <Card>
            <CardHeader>
                <CardTitle>
                    <h2>{periodLabel}</h2>
                </CardTitle>
            </CardHeader>
            <CardContent>
                <div className="grid grid-cols-7 gap-2 text-center text-xs uppercase tracking-wide text-muted-foreground">
                    <span>Sun</span>
                    <span>Mon</span>
                    <span>Tue</span>
                    <span>Wed</span>
                    <span>Thu</span>
                    <span>Fri</span>
                    <span>Sat</span>
                </div>
                <div className="mt-3 grid grid-cols-7 gap-2">
                    {days.map((day) => {
                        const isSelected = selectedDate === day.date;
                        return (
                            <Button
                                key={day.date}
                                variant={isSelected ? "default" : "outline"}
                                className="h-16 flex-col gap-1"
                                disabled={!day.has_conversations}
                                onClick={() => onSelectDate(day.date)}
                                aria-label={formatDayLabel(day.date)}
                            >
                                <span className="text-sm font-semibold">{dayNumber(day.date)}</span>
                                {day.has_conversations ? (
                                    <Badge variant="secondary" className="min-w-5 justify-center px-1 text-[10px]">
                                        {day.conversation_count}
                                    </Badge>
                                ) : (
                                    <span className="text-[10px] text-muted-foreground">0</span>
                                )}
                            </Button>
                        );
                    })}
                </div>
            </CardContent>
        </Card>
    );
}