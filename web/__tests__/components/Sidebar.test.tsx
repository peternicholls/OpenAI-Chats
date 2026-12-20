import { describe, it, expect, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import { Sidebar } from '@/components/layout/Sidebar'
import DateBrowsePage from '@/app/date/page'
import { createWrapper } from '../utils/test-utils'

let mockPathname = '/date'
let mockSearchParams = new URLSearchParams()

vi.mock('next/navigation', () => ({
    usePathname: () => mockPathname,
    useParams: () => ({}),
    useRouter: () => ({ push: vi.fn() }),
    useSearchParams: () => mockSearchParams,
}))

vi.mock('@/components/layout/SidebarUiContext', () => ({
    useSidebarUi: () => ({
        isCollapsed: false,
        isMobileOpen: false,
        setMobileOpen: vi.fn(),
        toggleCollapsed: vi.fn(),
    }),
}))

vi.mock('@/components/tags/TagList', () => ({
    TagList: () => <div>Tags</div>,
}))

vi.mock('@/hooks/useDateBrowse', () => ({
    useDateBrowseCalendar: () => ({
        data: {
            period_start: '2026-05-01',
            period_end: '2026-05-31',
            period_unit: 'month',
            timezone: 'UTC',
            days: [
                { date: '2026-05-14', conversation_count: 2, has_conversations: true },
                { date: '2026-05-15', conversation_count: 0, has_conversations: false },
            ],
        },
        isError: false,
    }),
    useDateBrowseDay: () => ({
        data: {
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
        },
        isLoading: false,
    }),
    useUnknownDateBrowse: () => ({
        data: {
            label: 'Unknown date',
            total: 0,
            offset: 0,
            limit: 10,
            items: [],
        },
        isLoading: false,
    }),
}))

describe('Sidebar', () => {
    it('renders a separate date browsing entry', () => {
        mockPathname = '/date'
        mockSearchParams = new URLSearchParams()

        render(<Sidebar />, { wrapper: createWrapper() })

        const dateBrowseLink = screen.getByRole('link', { name: /browse by date/i })

        expect(dateBrowseLink).toBeInTheDocument()
        expect(dateBrowseLink).toHaveAttribute('href', '/date')
        expect(dateBrowseLink.className).toContain('bg-primary/10')
    })

    it('preserves the current browse surface when linking into date mode', () => {
        mockPathname = '/search'
        mockSearchParams = new URLSearchParams('q=release')

        render(<Sidebar />, { wrapper: createWrapper() })

        const dateBrowseLink = screen.getByRole('link', { name: /browse by date/i })

        expect(dateBrowseLink).toHaveAttribute('href', '/date?returnTo=%2Fsearch%3Fq%3Drelease')
    })
})

describe('DateBrowsePage', () => {
    it('keeps the sidebar and explicit return link usable when session storage is blocked', () => {
        const storage = vi.spyOn(window, 'sessionStorage', 'get').mockImplementation(() => {
            throw new DOMException('Storage is blocked', 'SecurityError')
        })
        const warning = vi.spyOn(console, 'warn').mockImplementation(() => {})

        try {
            mockPathname = '/search'
            mockSearchParams = new URLSearchParams('q=release')
            const sidebar = render(<Sidebar />, { wrapper: createWrapper() })
            expect(screen.getByRole('link', { name: /browse by date/i })).toHaveAttribute('href', '/date?returnTo=%2Fsearch%3Fq%3Drelease')
            sidebar.unmount()

            mockPathname = '/date'
            mockSearchParams = new URLSearchParams('returnTo=%2Fsearch%3Fq%3Drelease')
            const datePage = render(<DateBrowsePage />)
            expect(screen.getByRole('link', { name: /back to search/i })).toHaveAttribute('href', '/search?q=release')
            datePage.unmount()

            mockSearchParams = new URLSearchParams()
            render(<DateBrowsePage />)
            expect(screen.getByRole('link', { name: /back to conversations/i })).toHaveAttribute('href', '/')
        } finally {
            storage.mockRestore()
            warning.mockRestore()
        }
    })

    it('renders the functional date browsing view', () => {
        mockPathname = '/date'
        mockSearchParams = new URLSearchParams('returnTo=%2Fsearch%3Fq%3Drelease')

        render(<DateBrowsePage />)

        expect(screen.getByRole('heading', { name: /browse by date/i })).toBeInTheDocument()
        expect(screen.getByRole('heading', { name: /may 2026/i })).toBeInTheDocument()
        expect(screen.getByRole('heading', { name: /conversations on 2026-05-14/i })).toBeInTheDocument()
        expect(screen.getByRole('link', { name: /back to search/i })).toHaveAttribute('href', '/search?q=release')
        expect(screen.getByRole('link', { name: /test conversation 1/i })).toHaveAttribute('href', '/conversation/conv-001-test')
    })
})