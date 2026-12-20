import { describe, it, expect, vi } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { DateBrowseCalendar } from '@/components/search/DateBrowseCalendar'

describe('DateBrowseCalendar', () => {
    it('renders the visible period and highlights days with conversations', () => {
        const onSelectDate = vi.fn()

        render(
            <DateBrowseCalendar
                periodLabel="May 2026"
                periodStart="2026-05-01"
                days={[
                    { date: '2026-05-14', conversation_count: 2, has_conversations: true },
                    { date: '2026-05-15', conversation_count: 0, has_conversations: false },
                ]}
                selectedDate="2026-05-14"
                onSelectDate={onSelectDate}
            />
        )

        expect(screen.getByRole('heading', { name: /may 2026/i })).toBeInTheDocument()
        expect(screen.getByRole('button', { name: /may 14, 2026/i })).toBeEnabled()
        expect(screen.getByRole('button', { name: /may 15, 2026/i })).toBeDisabled()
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