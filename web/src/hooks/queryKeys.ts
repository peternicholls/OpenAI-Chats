const conversationLists = ["conversations", "list"] as const;
const infiniteConversationLists = ["conversations", "infinite"] as const;

export const queryKeys = {
    conversations: {
        all: ["conversations"] as const,
        lists: conversationLists,
        list: (filters: Record<string, unknown>) => [...conversationLists, filters] as const,
        infiniteLists: infiniteConversationLists,
        infinite: (filters: Record<string, unknown>, traversal: number) =>
            [...infiniteConversationLists, filters, traversal] as const,
        detail: (id: string) => ["conversations", "detail", id] as const,
    },
    search: {
        all: ["search"] as const,
        results: (filters: Record<string, unknown>) => ["search", "results", filters] as const,
    },
    dateBrowse: {
        all: ["date-browse"] as const,
        calendar: (filters: Record<string, unknown>) =>
            ["date-browse", "calendar", filters] as const,
        day: (filters: Record<string, unknown>) =>
            ["date-browse", "day", filters] as const,
        unknown: (filters: Record<string, unknown>) =>
            ["date-browse", "unknown", filters] as const,
    },
    tags: {
        all: ["tags"] as const,
        byConversation: (id: string) => ["tags", "conversation", id] as const,
    },
    favorites: {
        all: ["favorites"] as const,
    },
    import: {
        progress: ["import", "progress"] as const,
    },
    settings: {
        all: ["settings"] as const,
    },
    embeddings: {
        estimate: (model?: string) => ["embeddings", "estimate", model] as const,
    },
};
