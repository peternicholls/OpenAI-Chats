import { test, expect } from '@playwright/test'

test.describe('Date Browse', () => {
    test('preserves range across month and week navigation and recovers from empty periods', async ({ page }) => {
        const requests: URLSearchParams[] = []
        await page.route('**/api/conversations/calendar**', (route) => {
            const params = new URL(route.request().url()).searchParams
            requests.push(params)
            const start = params.get('period_start')!
            const unit = params.get('period_unit')!
            const day = unit === 'month' ? '2026-05-14' : '2026-05-11'
            const has = start.startsWith('2026-05') && !params.has('range_end')
            return route.fulfill({ json: {
                period_start: start, period_end: start === '2026-05-01' ? '2026-05-31' : '2026-06-30', period_unit: unit,
                previous_period_start: unit === 'week' ? '2026-04-26' : '2026-05-01',
                next_period_start: unit === 'week' ? '2026-05-10' : '2026-06-01',
                days: has ? [{ date: day, conversation_count: 1, has_conversations: true, is_in_range: true }] : [],
            } })
        })
        await page.route(/\/api\/conversations\/by-date\?/, (route) => route.fulfill({ json: { total: 0, items: [], limit: 20, offset: 0 } }))
        await page.route('**/api/conversations/by-date/unknown**', (route) => route.fulfill({ json: {
            label: 'Unknown date', total: 1, limit: 10, offset: 0,
            items: [{ id: 'undated', title: 'Undated fixture', create_time: null, message_count: 0 }],
        } }))
        await page.goto('/date?period=2026-05-01')
        await expect(page.getByRole('heading', { name: 'Conversations on 2026-05-14' })).toBeVisible()
        await page.getByLabel('End date').fill('2026-05-13')
        await page.getByRole('button', { name: 'Apply range' }).click()
        await expect(page.getByText('No conversations in this range for the visible period.')).toBeVisible()
        await expect(page.getByRole('heading', { name: 'Select a day with conversations' })).toBeVisible()
        await expect(page.getByRole('link', { name: /undated fixture/i })).toBeVisible()
        await page.getByRole('button', { name: 'Clear date range' }).click()
        await expect(page.getByLabel('End date')).toHaveValue('')
        await page.getByLabel('Start date').fill('2026-05-01')
        await page.getByRole('button', { name: 'Apply range' }).click()
        await expect.poll(() => requests.at(-1)?.get('range_start')).toBe('2026-05-01')
        await page.getByRole('button', { name: 'Next month' }).click()
        await expect(page.getByRole('heading', { name: 'June 2026' })).toBeVisible()
        await expect.poll(() => requests.at(-1)?.get('range_start')).toBe('2026-05-01')
        await page.getByRole('button', { name: 'Previous month' }).click()
        await expect(page.getByRole('heading', { name: 'May 2026' })).toBeVisible()
        await page.getByRole('button', { name: 'Week', exact: true }).click()
        await page.getByRole('button', { name: 'Next week' }).click()
        await expect(page.getByRole('heading', { name: 'Week of May 10, 2026' })).toBeVisible()
        await expect.poll(() => requests.at(-1)?.get('period_unit')).toBe('week')
        expect(requests.at(-1)?.get('range_start')).toBe('2026-05-01')
        await expect(page.getByRole('link', { name: /undated fixture/i })).toBeVisible()
    })

    test('enters date mode, opens a day result, reaches unknown-date results, and returns to the previous browse flow', async ({ page }) => {
        await page.route('**/api/tags', async (route) => {
            await route.fulfill({
                status: 200,
                contentType: 'application/json',
                body: JSON.stringify([]),
            })
        })

        await page.route('**/api/conversations/calendar**', async (route) => {
            await route.fulfill({
                status: 200,
                contentType: 'application/json',
                body: JSON.stringify({
                    period_unit: 'month',
                    period_start: '2026-05-01',
                    period_end: '2026-05-31',
                    timezone: 'UTC',
                    range_start: null,
                    range_end: null,
                    unknown_date_count: 1,
                    days: [
                        { date: '2026-05-14', conversation_count: 2, has_conversations: true },
                        { date: '2026-05-15', conversation_count: 0, has_conversations: false },
                    ],
                }),
            })
        })

        await page.route((url) => url.pathname === '/api/conversations/by-date/unknown', async (route) => {
            await route.fulfill({
                status: 200,
                contentType: 'application/json',
                body: JSON.stringify({
                    label: 'Unknown date',
                    total: 1,
                    offset: 0,
                    limit: 10,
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
                }),
            })
        })

        await page.route((url) => url.pathname === '/api/conversations/by-date', async (route) => {
            await route.fulfill({
                status: 200,
                contentType: 'application/json',
                body: JSON.stringify({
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
                }),
            })
        })

        await page.route('**/api/conversations/conv-001-test', async (route) => {
            await route.fulfill({
                status: 200,
                contentType: 'application/json',
                body: JSON.stringify({
                    id: 'conv-001-test',
                    title: 'Test Conversation 1',
                    create_time: 1700000000,
                    update_time: 1700001000,
                    model: 'gpt-4',
                    message_count: 2,
                    tags: [],
                    is_favorite: false,
                    messages: [
                        { id: 'm1', role: 'user', content: 'Hello', create_time: 1700000000, attachments: [] },
                        { id: 'm2', role: 'assistant', content: 'World', create_time: 1700000100, attachments: [] },
                    ],
                }),
            })
        })

        await page.goto('/search?q=release')

        await page.getByRole('link', { name: /browse by date/i }).click()

        await expect(page).toHaveURL(/\/date\?returnTo=%2Fsearch%3Fq%3Drelease/)
        await expect(page.getByRole('link', { name: /back to search/i })).toBeVisible()
        await expect(page.getByRole('heading', { name: /unknown date/i })).toBeVisible()
        await expect(page.getByRole('link', { name: /unknown conversation/i })).toHaveAttribute('href', '/conversation/conv-unknown-test')

        const dayResult = page.getByRole('main').getByRole('link', { name: /test conversation 1/i })
        await expect(dayResult).toHaveAttribute('href', '/conversation/conv-001-test')
        await dayResult.click()
        await expect(page).toHaveURL(/\/conversation\/conv-001-test/, { timeout: 15_000 })
        await expect(page.getByText('Hello')).toBeVisible()

        await page.goBack()
        await expect(page.getByRole('heading', { name: /unknown date/i })).toBeVisible()
        await page.getByRole('link', { name: /back to search/i }).click()

        await expect(page).toHaveURL(/\/search\?q=release/)
    })
})