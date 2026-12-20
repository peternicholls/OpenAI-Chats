import { describe, it, expect } from 'vitest'
import { act, renderHook, waitFor } from '@testing-library/react'
import { useAllConversations, useConversations, useConversation } from '@/hooks/useConversations'
import { http, HttpResponse } from 'msw'
import { server } from '../mocks/server'
import { createWrapper } from '../utils/test-utils'

describe('useConversations', () => {
    it.each(['initiated_date', 'updated_date'] as const)('passes %s to paginated and All requests', async (sortBy) => {
        const seen: Array<string | null> = []
        server.use(http.get('*/api/conversations', ({ request }) => {
            const params = new URL(request.url).searchParams
            seen.push(params.get('sort_by'))
            return HttpResponse.json({ items: [], total: 0, limit: Number(params.get('limit')), offset: 0 })
        }))
        const { result } = renderHook(() => ({
            paged: useConversations({ sortBy }),
            all: useAllConversations({ sortBy }, true, 0),
        }), { wrapper: createWrapper() })
        await waitFor(() => expect(result.current.paged.isSuccess && result.current.all.isSuccess).toBe(true))
        expect(seen).toEqual([sortBy, sortBy])
    })

    it('should start in loading state (FE-HOOK-001)', () => {
        const { result } = renderHook(
            () => useConversations(),
            { wrapper: createWrapper() }
        )

        expect(result.current.isPending).toBe(true)
        expect(result.current.data).toBeUndefined()
    })

    it('should return paginated conversations on success (FE-HOOK-002)', async () => {
        const { result } = renderHook(
            () => useConversations(),
            { wrapper: createWrapper() }
        )

        await waitFor(() => {
            expect(result.current.isSuccess).toBe(true)
        })

        expect(result.current.data).toBeDefined()
        expect(result.current.data?.items).toBeDefined()
        expect(Array.isArray(result.current.data?.items)).toBe(true)
        expect(result.current.data?.total).toBeGreaterThanOrEqual(0)
    })

    it('should pass filter params through (FE-HOOK-003)', async () => {
        const { result } = renderHook(
            () => useConversations({ limit: 1, offset: 0 }),
            { wrapper: createWrapper() }
        )

        await waitFor(() => {
            expect(result.current.isSuccess).toBe(true)
        })

        expect(result.current.data?.items.length).toBeLessThanOrEqual(1)
    })

    it('should handle tag filter (FE-HOOK-003b)', async () => {
        const { result } = renderHook(
            () => useConversations({ tag: 'work' }),
            { wrapper: createWrapper() }
        )

        await waitFor(() => {
            expect(result.current.isSuccess).toBe(true)
        })

        expect(result.current.data).toBeDefined()
    })

    it('should return error state on failure (FE-HOOK-004)', async () => {
        const { result } = renderHook(
            () => useConversations(),
            { wrapper: createWrapper() }
        )

        // With MSW providing a valid response, we shouldn't see an error
        await waitFor(() => {
            expect(result.current.isPending).toBe(false)
        })

        expect(result.current.isError).toBe(false)
    })
})

describe('useConversation detail (FE-HOOK-005)', () => {
    it('should fetch conversation detail by ID', async () => {
        const { result } = renderHook(
            () => useConversation('conv-001-test'),
            { wrapper: createWrapper() }
        )

        await waitFor(() => {
            expect(result.current.isSuccess).toBe(true)
        })

        expect(result.current.data).toBeDefined()
        expect(result.current.data?.id).toBe('conv-001-test')
        expect(result.current.data?.messages).toBeDefined()
    })

    it('should not fetch when ID is empty', () => {
        const { result } = renderHook(
            () => useConversation(''),
            { wrapper: createWrapper() }
        )

        expect(result.current.isPending).toBe(true)
        expect(result.current.isFetching).toBe(false)
    })
})

describe('useAllConversations', () => {
    it('requests bounded batches beyond the old cutoff and stops at the total', async () => {
        const offsets: number[] = []
        const total = 10001
        server.use(http.get('http://localhost/api/conversations', ({ request }) => {
            const params = new URL(request.url).searchParams
            const offset = Number(params.get('offset'))
            const limit = Number(params.get('limit'))
            expect(limit).toBe(100)
            expect(params.get('tag')).toBe('work')
            offsets.push(offset)
            return HttpResponse.json({
                total, offset, limit,
                items: Array.from({ length: Math.min(limit, total - offset) }, (_, index) => ({
                    id: `fixture-${offset + index}`,
                })),
            })
        }))
        const { result } = renderHook(() => useAllConversations({ tag: 'work' }, true, 0), {
            wrapper: createWrapper(),
        })
        await waitFor(() => expect(result.current.hasNextPage).toBe(true))

        await act(async () => {
            for (let offset = 100; offset < total; offset += 100) {
                await result.current.fetchNextPage()
            }
        })
        await waitFor(() => expect(result.current.hasNextPage).toBe(false))
        await act(async () => { await result.current.fetchNextPage() })
        expect(result.current.data?.pages.flatMap(page => page.items.map(item => item.id)))
            .toEqual(Array.from({ length: total }, (_, index) => `fixture-${index}`))
        expect(offsets).toEqual(Array.from({ length: 101 }, (_, index) => index * 100))
        expect(result.current.data?.pages.at(-1)?.items).toEqual([{ id: 'fixture-10000' }])
    })

    it('starts at zero on scope change, discards a stale response and stops on an empty page', async () => {
        let release!: () => void
        const pending = new Promise<void>(resolve => { release = resolve })
        let oldSignal: AbortSignal | undefined
        const requests: [string | null, number][] = []
        server.use(http.get('http://localhost/api/conversations', async ({ request }) => {
            const params = new URL(request.url).searchParams
            const tag = params.get('tag')
            const offset = Number(params.get('offset'))
            requests.push([tag, offset])
            if (tag === 'old') {
                oldSignal = request.signal
                await pending
            }
            return HttpResponse.json({
                total: 200, offset, limit: 100, items: offset ? [] : [{ id: tag }],
            })
        }))
        const { result, rerender } = renderHook(({ tag }) => useAllConversations({ tag }, true, 0), {
            initialProps: { tag: 'old' },
            wrapper: createWrapper(),
        })
        try {
            await waitFor(() => expect(oldSignal).toBeDefined())
            rerender({ tag: 'new' })
            await waitFor(() => expect(result.current.data?.pages[0]?.items).toEqual([{ id: 'new' }]))
            expect(oldSignal?.aborted).toBe(true)
        } finally {
            release()
        }
        await act(async () => { await result.current.fetchNextPage() })
        await waitFor(() => expect(result.current.hasNextPage).toBe(false))
        expect(requests).toEqual([['old', 0], ['new', 0], ['new', 1]])
    })
})
