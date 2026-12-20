import { describe, it, expect } from 'vitest'
import { renderHook, waitFor } from '@testing-library/react'
import { useSearch } from '@/hooks/useSearch'
import { createWrapper } from '../utils/test-utils'
import { http, HttpResponse } from 'msw'
import { server } from '../mocks/server'

describe('useSearch', () => {
    it('refetches date sort changes without changing search mode', async () => {
        const payloads: unknown[] = []
        server.use(http.post('*/api/search', async ({ request }) => {
            payloads.push(await request.json())
            return HttpResponse.json({ items: [], total: 0, offset: 0, limit: 20 })
        }))
        const { rerender } = renderHook(
            ({ sortBy }: { sortBy: 'initiated_date' | 'updated_date' }) =>
                useSearch({ query: 'release', searchType: 'hybrid', sortBy, order: 'asc' }),
            { wrapper: createWrapper(), initialProps: { sortBy: 'initiated_date' } }
        )
        await waitFor(() => expect(payloads).toContainEqual(expect.objectContaining({ sort_by: 'initiated_date', order: 'asc', search_type: 'hybrid' })))
        rerender({ sortBy: 'updated_date' })
        await waitFor(() => expect(payloads).toContainEqual(expect.objectContaining({ sort_by: 'updated_date', order: 'asc', search_type: 'hybrid' })))
    })
    it('should not fetch when query is empty', () => {
        const { result } = renderHook(
            () => useSearch({ query: '' }),
            { wrapper: createWrapper() }
        )

        expect(result.current.isLoading).toBe(false)
        expect(result.current.isFetching).toBe(false)
        expect(result.current.data).toBeUndefined()
    })

    it('should not fetch when enabled is false', () => {
        const { result } = renderHook(
            () => useSearch({ query: 'test', enabled: false }),
            { wrapper: createWrapper() }
        )

        expect(result.current.isLoading).toBe(false)
        expect(result.current.data).toBeUndefined()
    })

    it('should fetch when query is provided and enabled', async () => {
        const { result } = renderHook(
            () => useSearch({ query: 'hello' }),
            { wrapper: createWrapper() }
        )

        // Initial state is loading
        expect(result.current.isLoading).toBe(true)

        // Wait for the query to complete
        await waitFor(() => {
            expect(result.current.isLoading).toBe(false)
        })

        // Should have data
        expect(result.current.data).toBeDefined()
        expect(result.current.data?.items).toBeDefined()
    })

    it('should include search type in query', async () => {
        const { result } = renderHook(
            () => useSearch({ query: 'test', searchType: 'keyword' }),
            { wrapper: createWrapper() }
        )

        await waitFor(() => {
            expect(result.current.isLoading).toBe(false)
        })

        expect(result.current.data).toBeDefined()
    })
})
