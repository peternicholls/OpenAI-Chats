"use client";

import Link from "next/link";
import { Button } from "@/components/ui/button";
import { Pagination } from "@/components/common/Pagination";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import type { DateBrowseResponse, UnknownDateGroupResponse } from "@/types";

interface DateBrowseResultsProps {
    selectedDate?: string;
    dayResult?: DateBrowseResponse;
    unknownGroup?: UnknownDateGroupResponse;
    isDayLoading: boolean;
    isUnknownLoading: boolean;
    onRetryDay?: () => void;
    onRetryUnknown?: () => void;
    onDayPage?: (offset: number) => void;
    onUnknownPage?: (offset: number) => void;
}

function ResultsError({ message, retryLabel, onRetry }: {
    message: string;
    retryLabel: string;
    onRetry: () => void;
}) {
    return (
        <div className="space-y-2">
            <p role="alert" className="text-sm text-destructive">{message}</p>
            <Button variant="outline" size="sm" onClick={onRetry}>{retryLabel}</Button>
        </div>
    );
}

function formatTimestamp(timestamp: number | null): string {
    if (timestamp == null) return "Unknown date";
    return new Date(timestamp * 1000).toLocaleString();
}

function ConversationLinks({
    items,
}: {
    items: Array<{ id: string; title: string | null; create_time: number | null; message_count: number }>;
}) {
    return (
        <div className="grid gap-3">
            {items.map((item) => (
                <Link key={item.id} href={`/conversation/${item.id}`}>
                    <Card className="cursor-pointer transition-colors hover:bg-accent/40">
                        <CardHeader className="pb-2">
                            <CardTitle className="text-base">{item.title || "[Untitled]"}</CardTitle>
                            <CardDescription>
                                {formatTimestamp(item.create_time)} • {item.message_count} messages
                            </CardDescription>
                        </CardHeader>
                    </Card>
                </Link>
            ))}
        </div>
    );
}

export function DateBrowseResults({
    selectedDate,
    dayResult,
    unknownGroup,
    isDayLoading,
    isUnknownLoading,
    onRetryDay,
    onRetryUnknown,
    onDayPage,
    onUnknownPage,
}: DateBrowseResultsProps) {
    return (
        <div className="space-y-6">
            <Card>
                <CardHeader>
                    <CardTitle>
                        <h2>
                            {selectedDate
                                ? `Conversations on ${selectedDate}`
                                : "Select a day with conversations"}
                        </h2>
                    </CardTitle>
                    <CardDescription>
                        {selectedDate
                            ? "Choose a conversation from the selected initiated-date bucket."
                            : "Pick a day in the calendar to browse its conversations."}
                    </CardDescription>
                </CardHeader>
                <CardContent>
                    {isDayLoading ? (
                        <p className="text-sm text-muted-foreground">Loading day results...</p>
                    ) : onRetryDay ? (
                        <ResultsError message="Failed to load conversations for this date." retryLabel="Retry day results" onRetry={onRetryDay} />
                    ) : dayResult && dayResult.items.length > 0 ? (
                        <ConversationLinks items={dayResult.items} />
                    ) : (
                        <p className="text-sm text-muted-foreground">
                            {selectedDate
                                ? "No conversations are available for this date."
                                : "Choose a day to inspect its results."}
                        </p>
                    )}
                    {dayResult && onDayPage && <Pagination {...dayResult} onPageChange={onDayPage} />}
                </CardContent>
            </Card>

            <Card>
                <CardHeader>
                    <CardTitle>
                        <h2>{unknownGroup?.label || "Unknown date"}</h2>
                    </CardTitle>
                    <CardDescription>
                        Conversations with missing initiated dates stay here instead of being placed on the calendar.
                    </CardDescription>
                </CardHeader>
                <CardContent>
                    {isUnknownLoading ? (
                        <p className="text-sm text-muted-foreground">Loading unknown-date conversations...</p>
                    ) : onRetryUnknown ? (
                        <ResultsError message="Failed to load unknown-date conversations." retryLabel="Retry unknown-date results" onRetry={onRetryUnknown} />
                    ) : unknownGroup && unknownGroup.items.length > 0 ? (
                        <ConversationLinks items={unknownGroup.items} />
                    ) : (
                        <p className="text-sm text-muted-foreground">No unknown-date conversations were found.</p>
                    )}
                    {unknownGroup && onUnknownPage && <Pagination {...unknownGroup} onPageChange={onUnknownPage} />}
                </CardContent>
            </Card>
        </div>
    );
}