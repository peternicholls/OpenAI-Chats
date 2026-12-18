"use client";

import { useQuery } from "@tanstack/react-query";
import { api } from "@/services/api";
import { queryKeys } from "@/hooks/queryKeys";
import type {
    DateBrowseCalendarFilters,
    DateBrowseDayFilters,
    UnknownDateBrowseFilters,
} from "@/types";

export function useDateBrowseCalendar(filters: DateBrowseCalendarFilters) {
    const { enabled = true, ...calendarFilters } = filters;

    return useQuery({
        queryKey: queryKeys.dateBrowse.calendar(calendarFilters),
        queryFn: () => api.getConversationCalendar(calendarFilters),
        enabled: enabled && !!calendarFilters.periodStart,
        staleTime: 30_000,
    });
}

export function useDateBrowseDay(filters: DateBrowseDayFilters) {
    const { enabled = true, ...dayFilters } = filters;

    return useQuery({
        queryKey: queryKeys.dateBrowse.day(dayFilters),
        queryFn: () => api.getConversationsByDate(dayFilters),
        enabled: enabled && !!dayFilters.date,
        staleTime: 30_000,
    });
}

export function useUnknownDateBrowse(filters: UnknownDateBrowseFilters = {}) {
    const { enabled = true, ...unknownFilters } = filters;

    return useQuery({
        queryKey: queryKeys.dateBrowse.unknown(unknownFilters),
        queryFn: () => api.getUnknownDateConversations(unknownFilters),
        enabled,
        staleTime: 30_000,
    });
}