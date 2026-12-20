import type {
    CalendarPeriodUnit,
    DateBrowseCalendarFilters,
    DateBrowseDayFilters,
    DateBrowseRange,
    UnknownDateBrowseFilters,
} from "@/types";

export function getViewerTimezone(): string {
    try {
        const timezone = Intl.DateTimeFormat().resolvedOptions().timeZone;
        return timezone || "UTC";
    } catch {
        return "UTC";
    }
}

export function resolveBrowseTimezone(timezone?: string): string {
    return timezone?.trim() || getViewerTimezone();
}

function addRange(query: URLSearchParams, { rangeStart, rangeEnd }: DateBrowseRange) {
    if (rangeStart) query.set("range_start", rangeStart);
    if (rangeEnd) query.set("range_end", rangeEnd);
}

export function buildCalendarQueryParams(
    filters: Pick<
        DateBrowseCalendarFilters,
        "periodUnit" | "periodStart" | "rangeStart" | "rangeEnd" | "timezone"
    >
): URLSearchParams {
    const query = new URLSearchParams();
    query.set("period_unit", filters.periodUnit);
    query.set("period_start", filters.periodStart);
    query.set("timezone", resolveBrowseTimezone(filters.timezone));

    addRange(query, filters);

    return query;
}

export function buildDateBrowseDayQueryParams(
    filters: Omit<DateBrowseDayFilters, "enabled">
): URLSearchParams {
    const query = new URLSearchParams();
    query.set("date", filters.date);
    query.set("timezone", resolveBrowseTimezone(filters.timezone));
    addRange(query, filters);

    if (filters.limit) {
        query.set("limit", String(filters.limit));
    }

    if (filters.offset) {
        query.set("offset", String(filters.offset));
    }

    return query;
}

export function buildUnknownDateQueryParams(
    filters: Pick<UnknownDateBrowseFilters, "limit" | "offset"> = {}
): URLSearchParams {
    const query = new URLSearchParams();

    if (filters.limit) {
        query.set("limit", String(filters.limit));
    }

    if (filters.offset) {
        query.set("offset", String(filters.offset));
    }

    return query;
}

export const DEFAULT_CALENDAR_PERIOD_UNIT: CalendarPeriodUnit = "month";