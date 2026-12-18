import { http, HttpResponse } from 'msw'

const API_URL = 'http://localhost:8000'

// Sample test data
export const mockConversations = [
    {
        id: 'conv-001-test',
        title: 'Test Conversation 1',
        create_time: 1700000000,
        update_time: 1700001000,
        message_count: 2,
        model: 'gpt-4',
        tags: [],
        is_favorite: false,
    },
    {
        id: 'conv-002-test',
        title: 'Test Conversation 2',
        create_time: 1700100000,
        update_time: 1700101000,
        message_count: 3,
        model: 'gpt-4',
        tags: ['work'],
        is_favorite: true,
    },
]

export const mockConversationDetail = {
    id: 'conv-001-test',
    title: 'Test Conversation 1',
    create_time: 1700000000,
    update_time: 1700001000,
    message_count: 2,
    model: 'gpt-4',
    tags: [],
    is_favorite: false,
    messages: [
        {
            id: 'msg-001',
            role: 'user',
            content: 'Hello, how are you?',
            create_time: 1700000000,
        },
        {
            id: 'msg-002',
            role: 'assistant',
            content: 'I am doing well, thank you for asking!',
            create_time: 1700000100,
        },
    ],
}

export const mockSearchResults = [
    {
        conversation_id: 'conv-001-test',
        title: 'Test Conversation 1',
        create_time: 1700000000,
        update_time: 1700001000,
        match_count: 1,
        preview: 'Hello, how are you?',
        relevance_score: 0.95,
    },
]

export const mockCalendarResponse = {
    period_unit: 'month',
    period_start: '2026-05-01',
    period_end: '2026-05-31',
    timezone: 'UTC',
    range_start: null,
    range_end: null,
    days: [
        {
            date: '2026-05-14',
            conversation_count: 2,
            has_conversations: true,
            is_selected: false,
            is_in_range: true,
        },
    ],
    unknown_date_count: 1,
}

export const mockDateBrowseResponse = {
    selected_date: '2026-05-14',
    timezone: 'UTC',
    total: mockConversations.length,
    offset: 0,
    limit: 20,
    items: mockConversations,
}

export const mockUnknownDateGroupResponse = {
    label: 'Unknown date',
    total: 1,
    offset: 0,
    limit: 20,
    items: [mockConversations[0]],
}

export const mockTags = [
    { name: 'work', count: 5 },
    { name: 'personal', count: 3 },
]

export const handlers = [
    // Health check
    http.get(`${API_URL}/api/health`, () => {
        return HttpResponse.json({ status: 'ok', database: 'connected' })
    }),

    // List conversations
    http.get(`${API_URL}/api/conversations`, ({ request }) => {
        const url = new URL(request.url)
        const limit = parseInt(url.searchParams.get('limit') || '50', 10)
        const offset = parseInt(url.searchParams.get('offset') || '0', 10)

        const items = mockConversations.slice(offset, offset + limit)
        return HttpResponse.json({
            total: mockConversations.length,
            offset,
            limit,
            items,
        })
    }),

    // Calendar browsing summary
    http.get(`${API_URL}/api/conversations/calendar`, ({ request }) => {
        const url = new URL(request.url)

        return HttpResponse.json({
            ...mockCalendarResponse,
            period_unit: url.searchParams.get('period_unit') || mockCalendarResponse.period_unit,
            period_start: url.searchParams.get('period_start') || mockCalendarResponse.period_start,
            timezone: url.searchParams.get('timezone') || mockCalendarResponse.timezone,
            range_start: url.searchParams.get('range_start'),
            range_end: url.searchParams.get('range_end'),
        })
    }),

    // Day-detail browsing
    http.get(`${API_URL}/api/conversations/by-date`, ({ request }) => {
        const url = new URL(request.url)
        const limit = parseInt(url.searchParams.get('limit') || '20', 10)
        const offset = parseInt(url.searchParams.get('offset') || '0', 10)

        return HttpResponse.json({
            ...mockDateBrowseResponse,
            selected_date: url.searchParams.get('date') || mockDateBrowseResponse.selected_date,
            timezone: url.searchParams.get('timezone') || mockDateBrowseResponse.timezone,
            limit,
            offset,
            items: mockConversations.slice(offset, offset + limit),
        })
    }),

    // Unknown-date group
    http.get(`${API_URL}/api/conversations/by-date/unknown`, ({ request }) => {
        const url = new URL(request.url)
        const limit = parseInt(url.searchParams.get('limit') || '20', 10)
        const offset = parseInt(url.searchParams.get('offset') || '0', 10)

        return HttpResponse.json({
            ...mockUnknownDateGroupResponse,
            limit,
            offset,
            items: mockUnknownDateGroupResponse.items.slice(offset, offset + limit),
        })
    }),

    // Get conversation by ID
    http.get(`${API_URL}/api/conversations/:id`, ({ params }) => {
        const { id } = params
        if (id === 'conv-001-test') {
            return HttpResponse.json(mockConversationDetail)
        }
        return HttpResponse.json({ detail: 'Not found' }, { status: 404 })
    }),

    // Search
    http.post(`${API_URL}/api/search`, async ({ request }) => {
        const body = await request.json() as { query?: string }
        if (!body.query) {
            return HttpResponse.json({ detail: 'Query required' }, { status: 422 })
        }
        return HttpResponse.json({
            total: mockSearchResults.length,
            offset: 0,
            limit: 20,
            items: mockSearchResults,
        })
    }),


    // List tags
    http.get(`${API_URL}/api/tags`, () => {
        return HttpResponse.json(mockTags)
    }),

    // Get conversation tags
    http.get(`${API_URL}/api/conversations/:id/tags`, () => {
        return HttpResponse.json(['work', 'important'])
    }),

    // Add tag
    http.post(`${API_URL}/api/conversations/:id/tags`, () => {
        return new HttpResponse(null, { status: 204 })
    }),

    // Remove tag
    http.delete(`${API_URL}/api/conversations/:id/tags/:tagName`, () => {
        return new HttpResponse(null, { status: 204 })
    }),

    // Toggle favorite
    http.post(`${API_URL}/api/conversations/:id/favorite`, () => {
        return HttpResponse.json({ is_favorite: true })
    }),

    // List favorites
    http.get(`${API_URL}/api/favorites`, () => {
        const favorites = mockConversations.filter(c => c.is_favorite)
        return HttpResponse.json({
            total: favorites.length,
            offset: 0,
            limit: 50,
            items: favorites,
        })
    }),

    // Import progress
    http.get(`${API_URL}/api/import/progress`, () => {
        return HttpResponse.json({
            status: 'idle',
            current: 0,
            total: 0,
            percent: 0,
            message: null,
        })
    }),

    // Import archive
    http.post(`${API_URL}/api/import`, () => {
        return HttpResponse.json({
            status: 'processing',
            current: 0,
            total: 0,
            percent: 0,
            message: 'Starting import...',
        }, { status: 202 })
    }),

    // Export conversation
    http.get(`${API_URL}/api/conversations/:id/export`, ({ request }) => {
        const url = new URL(request.url)
        const format = url.searchParams.get('format')

        const content = format === 'json'
            ? JSON.stringify(mockConversationDetail)
            : '# Test Conversation\n\nContent here'

        return new HttpResponse(content, {
            headers: {
                'Content-Type': format === 'json' ? 'application/json' : 'text/markdown',
                'Content-Disposition': `attachment; filename="conversation.${format}"`,
            },
        })
    }),

    // Settings
    http.get(`${API_URL}/api/settings`, () => {
        return HttpResponse.json({
            theme: 'system',
            default_export_format: 'md',
            messages_per_page: 50,
            default_search_type: 'keyword',
            openai_api_key_set: false,
        })
    }),

    http.put(`${API_URL}/api/settings`, async ({ request }) => {
        const body = await request.json() as Record<string, unknown>
        return HttpResponse.json({
            theme: 'system',
            default_export_format: 'md',
            messages_per_page: 50,
            default_search_type: 'keyword',
            openai_api_key_set: false,
            ...body,
        })
    }),
]
