import { useQuery } from "@tanstack/react-query";
import { api } from "@/services/api";
import { queryKeys } from "./queryKeys";
import type { SearchFilters } from "@/types";

export function useSearch(filters: SearchFilters & { enabled?: boolean }) {
    const { enabled = true, ...searchFilters } = filters;
    return useQuery({
        queryKey: queryKeys.search.results(searchFilters),
        queryFn: () => api.search(searchFilters),
        enabled: enabled && !!searchFilters.query,
        staleTime: 30_000,
    });
}
