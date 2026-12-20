import { useQuery, useMutation, useQueryClient, type InfiniteData } from "@tanstack/react-query";
import { api } from "@/services/api";
import type { Conversation, ConversationDetail, PaginatedResponse } from "@/types";
import { queryKeys } from "./queryKeys";

type ConversationPage = PaginatedResponse<Conversation>;

export function useFavorites() {
    return useQuery({
        queryKey: queryKeys.favorites.all,
        queryFn: () => api.listFavorites(),
    });
}

export function useToggleFavorite() {
    const queryClient = useQueryClient();
    return useMutation({
        mutationFn: (id: string) => api.toggleFavorite(id),
        onSuccess: ({ is_favorite }, id) => {
            const updateFavorite = <T extends Conversation | ConversationDetail>(conversation: T) =>
                conversation.id === id && conversation.is_favorite !== is_favorite
                    ? { ...conversation, is_favorite }
                    : conversation;
            const updatePage = (page: ConversationPage) => {
                const index = page.items.findIndex((item) => item.id === id && item.is_favorite !== is_favorite);
                if (index === -1) return page;
                const items = page.items.slice();
                items[index] = updateFavorite(items[index]);
                return { ...page, items };
            };

            queryClient.setQueryData<ConversationDetail>(queryKeys.conversations.detail(id),
                (detail) => detail && updateFavorite(detail));
            queryClient.setQueriesData<ConversationPage>({ queryKey: queryKeys.conversations.lists }, (page) => {
                if (!page) return undefined;
                const updated = updatePage(page);
                return updated !== page ? updated : undefined;
            });
            for (const query of queryClient.getQueryCache().findAll({ queryKey: queryKeys.conversations.infiniteLists })) {
                const update = () => {
                    const data = queryClient.getQueryData<InfiniteData<ConversationPage, number>>(query.queryKey);
                    if (!data) return;
                    const pages = data.pages.map(updatePage);
                    if (pages.some((page, index) => page !== data.pages[index])) {
                        // Keep any next-page error and retry state intact.
                        query.setState({ data: { ...data, pages } });
                    }
                };
                update();
                if (query.state.fetchStatus !== "idle") {
                    // An in-flight fetch can publish a snapshot of the old pages.
                    void query.promise?.then(update, update);
                }
            }
            void queryClient.invalidateQueries({ queryKey: queryKeys.favorites.all });
        },
    });
}
