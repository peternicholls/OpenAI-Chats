import { describe, it, expect, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { DateBrowseResults } from '@/components/search/DateBrowseResults'

describe('DateBrowseResults', () => {
    it('distinguishes failed queries from empty results and retries each group separately', async () => {
        const user = userEvent.setup()
        const onRetryDay = vi.fn()
        const onRetryUnknown = vi.fn()
        render(
            <DateBrowseResults
                selectedDate="2026-05-14"
                isDayLoading={false}
                isUnknownLoading={false}
                onRetryDay={onRetryDay}
                onRetryUnknown={onRetryUnknown}
            />
        )

        expect(screen.getByText(/failed to load conversations for this date/i)).toBeInTheDocument()
        expect(screen.getByText(/failed to load unknown-date conversations/i)).toBeInTheDocument()
        expect(screen.queryByText(/no conversations are available/i)).not.toBeInTheDocument()
        expect(screen.queryByText(/no unknown-date conversations were found/i)).not.toBeInTheDocument()

        await user.click(screen.getByRole('button', { name: /retry day results/i }))
        expect(onRetryDay).toHaveBeenCalledOnce()
        expect(onRetryUnknown).not.toHaveBeenCalled()
        await user.click(screen.getByRole('button', { name: /retry unknown-date results/i }))
        expect(onRetryUnknown).toHaveBeenCalledOnce()
    })

    it('renders selected-day conversations and the unknown-date group', () => {
        render(
            <DateBrowseResults
                selectedDate="2026-05-14"
                dayResult={{
                    selected_date: '2026-05-14',
                    timezone: 'UTC',
                    total: 1,
                    offset: 0,
                    limit: 20,
                    items: [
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
                    ],
                }}
                unknownGroup={{
                    label: 'Unknown date',
                    total: 1,
                    offset: 0,
                    limit: 20,
                    items: [
                        {
                            id: 'conv-unknown-test',
                            title: 'Unknown Conversation',
                            create_time: null,
                            update_time: 1700001000,
                            message_count: 1,
                            model: 'gpt-4',
                            tags: [],
                            is_favorite: false,
                        },
                    ],
                }}
                isDayLoading={false}
                isUnknownLoading={false}
            />
        )

        expect(screen.getByRole('heading', { name: /conversations on 2026-05-14/i })).toBeInTheDocument()
        expect(screen.getByRole('link', { name: /test conversation 1/i })).toHaveAttribute('href', '/conversation/conv-001-test')
        expect(screen.getByRole('heading', { name: /unknown date/i })).toBeInTheDocument()
        expect(screen.getByRole('link', { name: /unknown conversation/i })).toHaveAttribute('href', '/conversation/conv-unknown-test')
    })

    it('renders a clear empty state when no day is selected', () => {
        render(
            <DateBrowseResults
                selectedDate={undefined}
                dayResult={undefined}
                unknownGroup={undefined}
                isDayLoading={false}
                isUnknownLoading={false}
            />
        )

        expect(screen.getByText(/select a day with conversations/i)).toBeInTheDocument()
    })

    it('renders loading copy while fetching day and unknown-date results', () => {
        render(
            <DateBrowseResults
                selectedDate="2026-05-14"
                dayResult={undefined}
                unknownGroup={undefined}
                isDayLoading={true}
                isUnknownLoading={true}
            />
        )

        expect(screen.getByText(/loading day results/i)).toBeInTheDocument()
        expect(screen.getByText(/loading unknown-date conversations/i)).toBeInTheDocument()
    })
})