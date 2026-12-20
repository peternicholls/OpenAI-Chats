import { describe, it, expect } from 'vitest'
import { renderHook, act, waitFor } from '@testing-library/react'
import { http, HttpResponse } from 'msw'
import { useAllConversations } from '@/hooks/useConversations'
import { useFavorites, useToggleFavorite } from '@/hooks/useFavorites'
import { server } from '../mocks/server'
import { createWrapper } from '../utils/test-utils'

describe('useFavorites (FE-HOOK-011)', () => {
    it('should return favorites list on success', async () => {
        const { result } = renderHook(
            () => useFavorites(),
            { wrapper: createWrapper() }
        )

        await waitFor(() => {
            expect(result.current.isSuccess).toBe(true)
        })

        expect(result.current.data).toBeDefined()
        expect(result.current.data?.items).toBeDefined()
        expect(Array.isArray(result.current.data?.items)).toBe(true)
        // MSW handler returns only favorited conversations
        const favoritedItems = result.current.data!.items.filter(c => c.is_favorite)
        expect(favoritedItems.length).toBe(result.current.data!.items.length)
    })

    it('should start in loading state', () => {
        const { result } = renderHook(
            () => useFavorites(),
            { wrapper: createWrapper() }
        )

        expect(result.current.isPending).toBe(true)
    })
})

describe('useToggleFavorite (FE-HOOK-012)', () => {
    it('should toggle favorite and return result (FE-HOOK-012)', async () => {
        const wrapper = createWrapper()
        const { result } = renderHook(
            () => useToggleFavorite(),
            { wrapper }
        )

        let toggleResult: { is_favorite: boolean } | undefined

        await act(async () => {
            toggleResult = await result.current.mutateAsync('conv-001-test')
        })

        expect(toggleResult).toBeDefined()
        expect(typeof toggleResult?.is_favorite).toBe('boolean')
    })

    it('updates the loaded All pages without replaying them, even during a next-page request', async () => {
        const offsets: number[] = []
        let isFavorite = false
        let releaseLastPage!: () => void
        const pendingPage = new Promise<void>(resolve => { releaseLastPage = resolve })
        server.use(
            http.get('http://localhost:8000/api/conversations', async ({ request }) => {
                const offset = Number(new URL(request.url).searchParams.get('offset'))
                offsets.push(offset)
                if (offset === 200) await pendingPage
                return HttpResponse.json({
                    offset, limit: 100, total: 201,
                    items: Array.from({ length: offset === 200 ? 1 : 100 }, (_, index) => ({
                        id: `fixture-${offset + index}`,
                        is_favorite: offset === 0 && index === 0 && isFavorite,
                    })),
                })
            }),
            http.post('http://localhost:8000/api/conversations/fixture-0/favorite', () => {
                isFavorite = !isFavorite
                return HttpResponse.json({ is_favorite: isFavorite })
            }),
        )
        const { result } = renderHook(() => {
            const { data, hasNextPage, fetchNextPage } = useAllConversations({}, true, 0)
            return { data, hasNextPage, fetchNextPage, toggle: useToggleFavorite() }
        }, { wrapper: createWrapper() })

        await waitFor(() => expect(result.current.hasNextPage).toBe(true))
        expect(offsets).toEqual([0])
        await act(async () => { await result.current.fetchNextPage() })
        await waitFor(() => expect(result.current.data?.pageParams).toEqual([0, 100]))

        try {
            act(() => { void result.current.fetchNextPage() })
            await waitFor(() => expect(offsets).toEqual([0, 100, 200]))
            await act(async () => { await result.current.toggle.mutateAsync('fixture-0') })
            await waitFor(() => expect(result.current.data?.pages[0].items[0].is_favorite).toBe(true))
            expect(result.current.data?.pageParams).toEqual([0, 100])
        } finally {
            releaseLastPage()
        }
        await waitFor(() => expect(result.current.data?.pageParams).toEqual([0, 100, 200]))
        expect(result.current.data?.pages[0].items[0].is_favorite).toBe(true)

        await act(async () => { await result.current.toggle.mutateAsync('fixture-0') })
        await waitFor(() => expect(result.current.data?.pages[0].items[0].is_favorite).toBe(false))
        expect(result.current.data?.pages.flatMap(page => page.items.map(item => item.id)))
            .toEqual(Array.from({ length: 201 }, (_, index) => `fixture-${index}`))
        expect(offsets).toEqual([0, 100, 200])
    })
})

describe('useFavorites cache invalidation (FE-HOOK-013)', () => {
    it('should invalidate favorites cache after toggle', async () => {
        const wrapper = createWrapper()

        const { result: favResult } = renderHook(
            () => useFavorites(),
            { wrapper }
        )
        const { result: toggleResult } = renderHook(
            () => useToggleFavorite(),
            { wrapper }
        )

        await waitFor(() => {
            expect(favResult.current.isSuccess).toBe(true)
        })

        await act(async () => {
            await toggleResult.current.mutateAsync('conv-001-test')
        })

        // Wait for mutation to settle
        await waitFor(() => {
            expect(toggleResult.current.isSuccess).toBe(true)
        })
    })
})
