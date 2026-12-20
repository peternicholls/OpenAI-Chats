import type {
    CalendarPeriodUnit,
    DateBrowseCalendarFilters,
    DateBrowseDayFilters,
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

    if (filters.rangeStart) {
        query.set("range_start", filters.rangeStart);
    }

    if (filters.rangeEnd) {
        query.set("range_end", filters.rangeEnd);
    }

    return query;
}

export function buildDateBrowseDayQueryParams(
    filters: Pick<DateBrowseDayFilters, "date" | "timezone" | "limit" | "offset">
): URLSearchParams {
    const query = new URLSearchParams();
    query.set("date", filters.date);
    query.set("timezone", resolveBrowseTimezone(filters.timezone));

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