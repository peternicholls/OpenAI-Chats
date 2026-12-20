import { describe, it, expect, vi } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { DateBrowseCalendar } from '@/components/search/DateBrowseCalendar'

describe('DateBrowseCalendar', () => {
    it('renders dated and empty days but disables dates outside an active range', () => {
        const onSelectDate = vi.fn()

        render(
            <DateBrowseCalendar
                periodLabel="May 2026"
                periodStart="2026-05-01"
                days={[
                    { date: '2026-05-14', conversation_count: 2, has_conversations: true, is_in_range: true },
                    { date: '2026-05-15', conversation_count: 0, has_conversations: false },
                    { date: '2026-05-16', conversation_count: 0, has_conversations: false, is_in_range: true },
                ]}
                selectedDate="2026-05-14"
                rangeActive
                onSelectDate={onSelectDate}
            />
        )

        expect(screen.getByRole('heading', { name: /may 2026/i })).toBeInTheDocument()
        expect(screen.getByRole('button', { name: /may 14, 2026/i })).toBeEnabled()
        expect(screen.getByRole('button', { name: /may 15, 2026/i })).toBeDisabled()
        fireEvent.click(screen.getByRole('button', { name: /may 16, 2026/i }))
        expect(onSelectDate).toHaveBeenCalledWith('2026-05-16')
        expect(screen.getByText('2')).toBeInTheDocument()
    })

    it('calls onSelectDate when a day with conversations is clicked', () => {
        const onSelectDate = vi.fn()

        render(
            <DateBrowseCalendar
                periodLabel="May 2026"
                periodStart="2026-05-01"
                days={[
                    { date: '2026-05-14', conversation_count: 2, has_conversations: true },
                ]}
                selectedDate={undefined}
                onSelectDate={onSelectDate}
            />
        )

        fireEvent.click(screen.getByRole('button', { name: /may 14, 2026/i }))

        expect(onSelectDate).toHaveBeenCalledWith('2026-05-14')
    })
})