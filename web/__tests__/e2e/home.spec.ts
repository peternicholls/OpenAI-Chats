import { test, expect } from '@playwright/test'

test.describe('Home Page', () => {
    test('switches from initiated to last updated order without leaving the list', async ({ page }) => {
        const row = (id: string, create_time: number, update_time: number) => ({
            id, title: `Date sort ${id}`, create_time, update_time,
            message_count: 0, tags: [], is_favorite: false,
        })
        const older = row('older', 1700000000, 1700200000)
        const newer = row('newer', 1700100000, 1700100001)
        await page.route(/\/api\/conversations\?/, (route) => {
            const params = new URL(route.request().url()).searchParams
            const items = params.get('sort_by') === 'updated_date' ? [older, newer] : [newer, older]
            return route.fulfill({ json: { items, total: 2, offset: 0, limit: 20 } })
        })
        await page.goto('/')
        const cards = page.getByRole('main').getByRole('link', { name: /date sort (older|newer)/i })
        await expect(cards.first()).toContainText('Date sort newer')
        await page.getByRole('combobox', { name: 'Sort by' }).click()
        await page.getByRole('option', { name: 'Last updated date' }).click()
        await expect(cards.first()).toContainText('Date sort older')
        await expect(page).toHaveURL('/')
    })

    test('should display the main heading', async ({ page }) => {
        await page.goto('/')
        await expect(page.getByRole('heading', { level: 1 })).toBeVisible()
    })

    test('should display navigation elements', async ({ page }) => {
        await page.goto('/')
        await expect(page.getByRole('navigation', { name: 'Archive sections' })).toBeVisible()
    })

    test('should display search functionality', async ({ page }) => {
        await page.goto('/')
        await expect(page.getByPlaceholder(/search/i)).toBeVisible()
    })

    test('should display conversation list', async ({ page }) => {
        await page.goto('/')
        // Wait for conversations to load
        await page.waitForLoadState('networkidle')
        // Should have a list area for conversations
        await expect(page.locator('[data-testid="conversation-list"], main')).toBeVisible()
    })

    test('should be responsive on mobile', async ({ page }) => {
        await page.setViewportSize({ width: 375, height: 667 })
        await page.goto('/')
        await expect(page.locator('body')).toBeVisible()
        // Content should still be visible
        await expect(page.getByRole('heading', { level: 1 })).toBeVisible()
    })
})

test.describe('All conversations', () => {
    const rows = Array.from({ length: 205 }, (_, index) => ({
        id: `fixture-${index}`,
        title: `Fixture conversation ${index}`,
        create_time: 1700000000,
        update_time: 1700000000,
        message_count: 0,
        model: null,
        tags: [],
        is_favorite: false,
    }))

    test('keeps the scroll position and loaded batches when favoriting in All', async ({ page }) => {
        const offsets: number[] = []
        let failSave = false
        await page.route(/\/api\/settings$/, route => route.fulfill({ json: { items_per_page: 20 } }))
        await page.route(/\/api\/favorites\?/, route => route.fulfill({ json: { items: [] } }))
        await page.route(/\/api\/conversations\?/, route => {
            const params = new URL(route.request().url()).searchParams
            const limit = Number(params.get('limit'))
            const offset = Number(params.get('offset'))
            if (limit === 100 && params.get('sort_by') === 'initiated_date') offsets.push(offset)
            return route.fulfill({
                json: { items: rows.slice(offset, offset + limit), total: rows.length, offset, limit },
            })
        })
        await page.route(/\/api\/conversations\/fixture-204\/favorite$/, route => failSave
            ? route.fulfill({ status: 500, json: { detail: 'Save failed' } })
            : route.fulfill({ json: { is_favorite: true } }))

        await page.goto('/')
        await page.getByRole('button', { name: 'All', exact: true }).click()
        const list = page.getByRole('region', { name: 'All conversations' })
        await expect(list.getByText(rows[0].title, { exact: true })).toBeVisible()
        const last = list.getByRole('link').filter({ hasText: rows[204].title })
        await expect(async () => {
            await list.evaluate(element => { element.scrollTop = element.scrollHeight })
            await expect(last).toBeVisible({ timeout: 500 })
        }).toPass({ timeout: 6000 })
        const add = last.getByRole('button', { name: 'Add to favorites' })
        await add.scrollIntoViewIfNeeded()
        await expect(add).toBeInViewport({ ratio: 1 })
        const scrollTop = await list.evaluate(element => element.scrollTop)
        await add.click()
        const remove = last.getByRole('button', { name: 'Remove from favorites' })
        await expect(remove).toBeEnabled()
        expect(await list.evaluate(element => element.scrollTop)).toBe(scrollTop)

        failSave = true
        await remove.click()
        await expect(page.getByText('Failed to update favorite', { exact: true })).toBeVisible()
        await expect(remove).toBeEnabled()
        expect(await list.evaluate(element => element.scrollTop)).toBe(scrollTop)
        expect(offsets).toEqual([0, 100, 200])
    })

    test('loads batches on scroll, preserves rows on failure, and selects loaded rows', async ({ page }) => {
        const offsets: number[] = []
        let failFirst = true
        let failNext = true
        await page.route(/\/api\/settings$/, route => route.fulfill({ json: { items_per_page: 20 } }))
        await page.route(/\/api\/conversations\?/, route => {
            const params = new URL(route.request().url()).searchParams
            const limit = Number(params.get('limit'))
            const offset = Number(params.get('offset'))
            const isMainBatch = params.get('sort_by') === 'initiated_date' && limit >= 100
            if (isMainBatch && (limit > 100 || (offset === 0 && failFirst))) {
                failFirst = false
                return route.fulfill({
                    status: 422,
                    json: { detail: [{ loc: ['query', 'limit'], msg: 'Limit must be at most 100' }] },
                })
            }
            if (isMainBatch) offsets.push(offset)
            if (isMainBatch && offset === 100 && failNext) {
                failNext = false
                return route.fulfill({ status: 429, json: { detail: 'Try again later' } })
            }
            return route.fulfill({
                json: { items: rows.slice(offset, offset + limit), total: rows.length, offset, limit },
            })
        })
        await page.route(/\/api\/export\/batch\?/, route => route.fulfill({ body: 'Fixture export' }))

        await page.goto('/')
        await page.getByRole('button', { name: 'All', exact: true }).click()
        await expect(page.getByRole('main').getByRole('alert')).toContainText('limit: Limit must be at most 100')
        await expect(page.getByRole('button', { name: 'Pages', exact: true })).toBeVisible()
        await page.getByRole('button', { name: 'Retry', exact: true }).click()

        const list = page.getByRole('region', { name: 'All conversations' })
        await expect(list.getByText(rows[0].title, { exact: true })).toBeVisible()
        expect(offsets).toEqual([0])
        expect(await list.getByRole('link').count()).toBeLessThan(30)

        await page.getByRole('button', { name: 'Select', exact: true }).click()
        await page.getByRole('checkbox', { name: 'Select loaded conversations' }).click()
        await expect(page.getByText('100 selected', { exact: true })).toBeVisible()
        await list.evaluate(element => { element.scrollTop = element.scrollHeight })
        await expect(page.getByRole('main').getByRole('alert')).toContainText('Try again later')
        await expect(list.getByText(rows[99].title, { exact: true })).toBeVisible()
        await page.getByRole('button', { name: 'Retry', exact: true }).click()
        await expect.poll(() => offsets).toEqual([0, 100, 100])

        await expect(async () => {
            await list.evaluate(element => { element.scrollTop = element.scrollHeight })
            await expect(list.getByRole('checkbox', { name: `Select ${rows[204].title}` })).toBeVisible({
                timeout: 500,
            })
        }).toPass({ timeout: 6000 })
        await expect(list.getByRole('checkbox', { name: `Select ${rows[204].title}` })).not.toBeChecked()
        expect(offsets).toEqual([0, 100, 100, 200])

        const exportRequest = page.waitForRequest(/\/api\/export\/batch\?/)
        await page.getByRole('combobox').click()
        await page.getByRole('option', { name: 'Markdown' }).click()
        const request = await exportRequest
        const exportedIds = new URL(request.url()).searchParams.getAll('ids').flatMap(value => value.split(','))
        expect(exportedIds).toEqual(rows.slice(0, 100).map(row => row.id))

        await page.getByRole('button', { name: 'Pages', exact: true }).click()
        await expect(page.getByRole('main').getByText(rows[0].title, { exact: true })).toBeVisible()
        await expect(list).toHaveCount(0)
    })

    test('restores the top when sorting or changing to a narrower tag during a pending load', async ({ page }) => {
        let release!: () => void
        const pending = new Promise<void>(resolve => { release = resolve })
        await page.route(/\/api\/settings$/, route => route.fulfill({ json: { items_per_page: 20 } }))
        await page.route(/\/api\/tags$/, route => route.fulfill({
            json: [{ name: 'Work', count: 200 }, { name: 'Tiny', count: 1 }, { name: 'Empty', count: 0 }],
        }))
        await page.route(/\/api\/conversations\?/, async route => {
            const params = new URL(route.request().url()).searchParams
            const offset = Number(params.get('offset'))
            const limit = Number(params.get('limit'))
            const tag = params.get('tag')
            const matches = tag === 'Empty' ? []
                : tag === 'Tiny' ? rows.slice(4, 5)
                : tag === 'Work' ? rows.slice(0, 200) : rows
            const ordered = params.get('order') === 'asc' ? [...matches].reverse() : matches
            if (offset === 100 && !tag && params.get('order') === 'desc') await pending
            await route.fulfill({
                json: { items: ordered.slice(offset, offset + limit), total: matches.length, offset, limit },
            })
        })

        try {
            await page.goto('/')
            await page.getByRole('button', { name: 'All', exact: true }).click()
            const list = page.getByRole('region', { name: 'All conversations' })
            await expect(list.getByText(rows[0].title, { exact: true })).toBeVisible()
            const nextBatch = page.waitForRequest(request => new URL(request.url()).searchParams.get('offset') === '100')
            await list.evaluate(element => { element.scrollTop = element.scrollHeight })
            await nextBatch

            await page.getByTitle('Sort ascending').click()
            await expect(list.getByText(rows[204].title, { exact: true })).toBeVisible()
            expect(await list.evaluate(element => element.scrollTop)).toBe(0)
            release()
            await expect(list.getByText(rows[0].title, { exact: true })).toHaveCount(0)

            await page.getByText('Work(200)', { exact: true }).click()
            await expect(list.getByText(rows[199].title, { exact: true })).toBeVisible()
            await expect(async () => {
                await list.evaluate(element => { element.scrollTop = element.scrollHeight })
                await expect(list.getByText(rows[0].title, { exact: true })).toBeVisible({ timeout: 500 })
            }).toPass({ timeout: 6000 })
            await page.getByText('Tiny(1)', { exact: true }).click()
            await expect(list.getByRole('link')).toHaveCount(1)
            await expect(list.getByText(rows[4].title, { exact: true })).toBeVisible()
            await page.getByText('Empty(0)', { exact: true }).click()
            await expect(page.getByRole('main').getByText('No conversations yet', { exact: true })).toBeVisible()
            await page.getByRole('button', { name: 'Pages', exact: true }).click()
            await expect(page.getByRole('button', { name: 'All', exact: true })).toHaveCount(0)
        } finally {
            release()
        }
    })
})
