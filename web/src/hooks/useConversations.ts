"use client";

import { useInfiniteQuery, useQuery } from "@tanstack/react-query";
import { api } from "@/services/api";
import { queryKeys } from "@/hooks/queryKeys";
import type { ListFilters, Conversation, PaginatedResponse } from "@/types";

export const CONVERSATION_BATCH_SIZE = 100;

export function useConversations(filters: Partial<ListFilters> = {}, enabled = true) {
    return useQuery<PaginatedResponse<Conversation>>({
        queryKey: queryKeys.conversations.list(filters),
        queryFn: ({ signal }) =>
            api.listConversations({
                sortBy: filters.sortBy || "date",
                order: filters.order || "desc",
                limit: filters.limit || 50,
                offset: filters.offset || 0,
                tag: filters.tag,
            }, signal),
        enabled,
    });
}

export function useAllConversations(
    filters: Pick<Partial<ListFilters>, "sortBy" | "order" | "tag">,
    enabled: boolean,
    traversal: number,
) {
    return useInfiniteQuery({
        queryKey: queryKeys.conversations.infinite(filters, traversal),
        queryFn: ({ pageParam, signal }) =>
            api.listConversations({
                ...filters,
                limit: CONVERSATION_BATCH_SIZE,
                offset: pageParam,
            }, signal),
        initialPageParam: 0,
        getNextPageParam: (page) => {
            const nextOffset = page.offset + page.items.length;
            return page.items.length && nextOffset < page.total ? nextOffset : undefined;
        },
        enabled,
        gcTime: 0,
        retry: false,
        refetchOnWindowFocus: false,
        refetchOnReconnect: false,
    });
}

export function useConversation(id: string) {
    return useQuery({
        queryKey: queryKeys.conversations.detail(id),
        queryFn: () => api.getConversation(id),
        enabled: !!id,
    });
}

export function useInfiniteConversations(filters: Partial<ListFilters> = {}) {
    return useInfiniteQuery({
        queryKey: queryKeys.conversations.infinite(filters, 0),
        initialPageParam: filters.offset || 0,
        queryFn: ({ pageParam, signal }) =>
            api.listConversations({
                sortBy: filters.sortBy || "date",
                order: filters.order || "desc",
                limit: filters.limit || 50,
                offset: pageParam,
                tag: filters.tag,
            }, signal),
        getNextPageParam: (page) => {
            const nextOffset = page.offset + page.items.length;
            return page.items.length && nextOffset < page.total ? nextOffset : undefined;
        },
    });
}
