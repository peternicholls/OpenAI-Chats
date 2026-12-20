import { test, expect } from '@playwright/test'

test.describe('Date Browse', () => {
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

        await page.getByRole('link', { name: /test conversation 1/i }).click()
        await expect(page).toHaveURL(/\/conversation\/conv-001-test/, { timeout: 15_000 })
        await expect(page.getByText('Hello')).toBeVisible()

        await page.goBack()
        await expect(page.getByRole('heading', { name: /unknown date/i })).toBeVisible()
        await page.getByRole('link', { name: /back to search/i }).click()

        await expect(page).toHaveURL(/\/search\?q=release/)
    })
})