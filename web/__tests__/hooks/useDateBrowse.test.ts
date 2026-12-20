import { describe, it, expect, vi } from 'vitest'

vi.mock('@/lib/timezone', async () => {
    const actual = await vi.importActual<typeof import('@/lib/timezone')>('@/lib/timezone')
    return {
        ...actual,
        getViewerTimezone: vi.fn(() => 'Europe/London'),
    }
})

import { renderHook, waitFor } from '@testing-library/react'
import { queryKeys } from '@/hooks/queryKeys'
import { useDateBrowseCalendar, useDateBrowseDay, useUnknownDateBrowse } from '@/hooks/useDateBrowse'
import { createWrapper } from '../utils/test-utils'

describe('date browse query keys', () => {
    it('creates distinct calendar, day, and unknown-date keys', () => {
        const calendarKey = queryKeys.dateBrowse.calendar({
            periodUnit: 'month',
            periodStart: '2026-05-01',
            timezone: 'Europe/London',
        })
        const dayKey = queryKeys.dateBrowse.day({
            date: '2026-05-14',
            timezone: 'Europe/London',
            limit: 20,
            offset: 0,
        })
        const unknownKey = queryKeys.dateBrowse.unknown({ limit: 20, offset: 0 })

        expect(calendarKey[0]).toBe('date-browse')
        expect(dayKey[1]).toBe('day')
        expect(unknownKey[1]).toBe('unknown')
        expect(calendarKey).not.toEqual(dayKey)
        expect(dayKey).not.toEqual(unknownKey)
    })
})

describe('useDateBrowse hooks', () => {
    it('loads calendar data with viewer timezone fallback', async () => {
        const { result } = renderHook(
            () => useDateBrowseCalendar({ periodUnit: 'month', periodStart: '2026-05-01' }),
            { wrapper: createWrapper() }
        )

        await waitFor(() => {
            expect(result.current.isSuccess).toBe(true)
        })

        expect(result.current.data?.timezone).toBe('Europe/London')
        expect(result.current.data?.period_unit).toBe('month')
    })

    it('loads selected-day and unknown-date data', async () => {
        const { result: dayResult } = renderHook(
            () => useDateBrowseDay({ date: '2026-05-14', limit: 1 }),
            { wrapper: createWrapper() }
        )
        const { result: unknownResult } = renderHook(
            () => useUnknownDateBrowse({ limit: 1 }),
            { wrapper: createWrapper() }
        )

        await waitFor(() => {
            expect(dayResult.current.isSuccess).toBe(true)
            expect(unknownResult.current.isSuccess).toBe(true)
        })

        expect(dayResult.current.data?.selected_date).toBe('2026-05-14')
        expect(unknownResult.current.data?.label).toMatch(/unknown date/i)
    })
})