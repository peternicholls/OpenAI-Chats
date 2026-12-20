import { expect, test } from '@playwright/test'

for (const colorScheme of ['light', 'dark'] as const) {
    for (const width of [390, 1440]) {
        test(`nested transcript figures in ${colorScheme} at ${width}`, async ({ page }) => {
            await page.emulateMedia({ colorScheme })
            await page.setViewportSize({ width, height: 900 })
            const image = (fill: string) => 'data:image/svg+xml;base64,' + Buffer.from(
                `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 80 30"><ellipse cx="40" cy="15" rx="30" ry="10" fill="${fill}"/></svg>`
            ).toString('base64')
            const diagram = ['```mermaid', 'flowchart TD', ' A[Seed] --> B[Sprout]', ' C[(Store)] <--> B', '```'].join('\n')
            const segments = [
                { kind: 'markdown', text: '# Study notes\n\nBefore the figure\n\n## Observations\n\n### Growth stages' },
                { kind: 'layout', node: { kind: 'card', children: [
                    { kind: 'box', children: [
                        { kind: 'markdown', text: '**Growth**' },
                        { kind: 'icon', icon: 'arrow-down' },
                        { kind: 'figure', description: 'Leaf', image_url: image('#123456'), dark_image_url: image('#abcdef') },
                    ] },
                    { kind: 'caption', children: [{ kind: 'markdown', text: 'Two stages' }] },
                ] } },
                { kind: 'markdown', text: diagram },
                { kind: 'markdown', text: ['```mermaid', 'mindmap', ' root((Plant growth))', '  Leaves', '   Light', '  Roots', '   Water', '```'].join('\n') },
                { kind: 'layout', node: { kind: 'card', children: [
                    {kind: 'box', background: 'surface-secondary', children: [{kind: 'markdown', text: 'Branch'}]},
                    {kind: 'box', background: 'surface', children: [{kind: 'markdown', text: 'Outcome'}]},
                ] } },
                { kind: 'scenario', title: 'Experiment', assumption: 'Synthetic rates', caption: 'Illustrative',
                    initial: 25, step: 5, baseline: 100, gain: 4, source: 'Saved slider' },
                { kind: 'locations', title: 'Regional sites', source: 'Saved points', points: [
                    { name: 'Manchester', address: 'Manchester, United Kingdom' },
                    { name: 'Manchester', address: 'Manchester, USA' },
                ] },
                { kind: 'fallback', fallback_label: 'Unsupported layout or expression', text: '<script>unsafe()</script>' },
            ]
            await page.route('**/api/settings', route => route.fulfill({ json: { theme: 'system', sidebar_open: true, items_per_page: 50 } }))
            await page.route('**/api/conversations/figures', route => route.fulfill({ json: {
                id: 'figures', title: 'Plant study', create_time: 1700000000, update_time: 1700000000,
                message_count: 1, tags: [], is_favorite: false, model: 'test',
                messages: [{ id: 'seed', role: 'assistant', create_time: 1700000000, content: 'Plant', attachments: [], segments }],
            } }))
            await page.goto('/conversation/figures')
            await expect(page.getByRole('heading', { name: 'Study notes' })).toHaveCSS('font-size', '20px')
            await expect(page.getByRole('heading', { name: 'Observations' })).toHaveCSS('font-size', '18px')
            await expect(page.getByRole('heading', { name: 'Growth stages' })).toHaveCSS('font-size', '16px')
            await expect(page.getByText('Before the figure')).toHaveCSS('font-size', '14px')
            await expect(page.getByText('Two stages')).toHaveCSS('font-size', '12px')
            await expect(page.getByRole('img', { name: 'Leaf' })).toHaveAttribute('src', image(colorScheme === 'dark' ? '#abcdef' : '#123456'))
            const arrow = page.getByRole('img', { name: 'arrow down' })
            await expect(arrow).toBeVisible()
            const offset = await arrow.evaluate(el => {
                const bounds = el.getBoundingClientRect()
                const parent = el.parentElement!.getBoundingClientRect()
                return Math.abs(bounds.left + bounds.width / 2 - parent.left - parent.width / 2)
            })
            expect(offset).toBeLessThan(1)
            await expect(page.getByText('Two stages')).toBeVisible()
            const frame = page.locator('iframe[title^="Mermaid"]')
            await expect(frame).toHaveAttribute('sandbox', 'allow-scripts')
            await expect(frame.contentFrame().locator('svg')).toBeVisible()
            await expect(frame.contentFrame().locator('path[marker-start][marker-end]')).toHaveCount(1)
            await expect(frame).not.toHaveAttribute('height', '240')
            const mind = page.frameLocator('iframe[title="Mind map"]')
            const centre = mind.locator('.section-root text')
            await expect(centre).toBeVisible()
            await expect(centre).toHaveCSS('text-anchor','middle')
            await expect(mind.locator('.section-root circle')).toHaveCSS('fill','rgb(40, 106, 133)')
            const surface = colorScheme === 'dark' ? 'rgb(27, 27, 27)' : 'rgb(255, 255, 255)'
            await expect(mind.locator('html')).toHaveCSS('background-color',surface)
            const boxes = page.locator('[data-layout="card"]').last().locator('[data-layout="box"]')
            await expect(boxes.first()).toHaveCSS('background-color', colorScheme === 'dark' ? 'rgb(0, 0, 0)' : 'rgb(243, 244, 246)')
            if (colorScheme === 'dark') await expect(boxes.last()).toHaveCSS('background-color','rgb(48, 48, 48)')
            const map = page.locator('[data-layout="mermaid"]').last()
            await map.scrollIntoViewIfNeeded()
            const imageExport = page.waitForEvent('download')
            await map.getByRole('button', {name:'Download as image'}).click()
            expect((await imageExport).suggestedFilename()).toBe('diagram.png')
            const slider = page.getByRole('slider', { name: 'Support coverage' })
            await expect(slider).toHaveValue('25')
            await slider.press('ArrowRight')
            await expect(page.getByRole('img', { name: 'Without programme 100, with programme 220' })).toBeVisible()
            await expect(page.getByText('+120')).toBeVisible()
            await expect(page.getByRole('img', { name: /Regional map of England/ })).toBeVisible()
            const site = page.getByRole('button', { name: /Manchester, United Kingdom/ })
            await site.scrollIntoViewIfNeeded()
            await site.click()
            await expect(site).toHaveAttribute('aria-pressed', 'true')
            await expect(page.getByText(/No offline position/)).toBeVisible()
            await page.getByText('Unsupported layout or expression').click()
            await expect(page.getByText('<script>unsafe()</script>')).toBeVisible()
            expect(await page.locator('main').evaluate(el => el.scrollWidth - el.clientWidth)).toBeLessThanOrEqual(1)
        })
    }
}

test('native chart inspection, table, enlargement and PNG download', async ({page})=>{
    await page.route('**/api/conversations/chart-actions',route=>route.fulfill({json:{
        id:'chart-actions',title:'Chart actions',create_time:1700000000,update_time:1700000000,
        message_count:1,tags:[],is_favorite:false,model:'test',
        messages:[{id:'chart',role:'assistant',create_time:1700000000,content:'Growth',attachments:[],
            segments:[{kind:'chart',chart:{chartType:'line',xKey:'year',series:[{
                dataKey:'rate',label:'Growth',valueSuffix:'%',band:{lowerKey:'lo',upperKey:'hi'},
            }],data:[{year:'Y1',rate:31,lo:25,hi:33},{year:'Y2',rate:37,lo:30,hi:46}]}}]}],
    }}))
    await page.goto('/conversation/chart-actions')
    const figure=page.getByTestId('transcript-chart')
    const plot=figure.locator('canvas')
    await plot.hover({position:{x:64,y:145}})
    await expect(page.getByRole('tooltip')).toContainText('31%')
    await expect(page.getByRole('tooltip')).toContainText('25%–33%')
    // The point markers and stroke occupy very little of the transparent canvas.
    const painted = await plot.evaluate((element: HTMLCanvasElement) => {
        const {width,height}=element
        const pixels=element.getContext('2d')!.getImageData(0,0,width,height).data
        let count=0
        for(let i=3;i<pixels.length;i+=4) if(pixels[i]) count++
        return count/(width*height)
    })
    expect(painted).toBeGreaterThan(0)
    expect(painted).toBeLessThan(0.08)
    await plot.press('ArrowRight')
    await expect(page.getByRole('tooltip')).toContainText('37%')
    await figure.getByRole('button',{name:'Chart options'}).click()
    await page.getByRole('menuitem',{name:'View as table'}).click()
    await expect(figure.getByRole('table')).toContainText('46%')
    await figure.getByRole('button',{name:'Chart options'}).click()
    await page.getByRole('menuitem',{name:'View as chart'}).click()
    await expect(plot).toBeVisible()
    await figure.getByRole('button',{name:'Enlarge'}).click()
    await expect(page.getByRole('dialog').locator('canvas')).toBeVisible()
    await page.keyboard.press('Escape')
    await expect(page.getByRole('dialog')).toHaveCount(0)
    const pending=page.waitForEvent('download')
    await figure.getByRole('button',{name:'Download as image'}).click()
    const file=await pending
    expect(file.suggestedFilename()).toMatch(/\.png$/)
    const chunks:Buffer[]=[]
    for await(const chunk of await file.createReadStream()) chunks.push(chunk)
    const png=Buffer.concat(chunks)
    expect(png.slice(1,4).toString()).toBe('PNG')
    expect(png.readUInt32BE(16)).toBe(1800)
    expect(png.readUInt32BE(20)).toBe(1080)
})

test('gallery controls change diagrams independently and keep saved code inert', async ({ page }) => {
    const image = 'data:image/svg+xml;base64,' + Buffer.from(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 40 20"><rect width="20" height="10"/></svg>'
    ).toString('base64')
    const slides = Array.from({ length: 22 }, (_, i) => ({
        label: 'Sample ' + (i+1), detail: 'Explanation ' + (i+1), image_url: image, dark_image_url: image,
    }))
    const segments = [true, false].map(reconstructed => ({
        kind: 'gallery', source: '<script>document.title="Executed"</script>',
        gallery: { title: reconstructed ? 'Gallery' : 'Explorer', reconstructed, slides },
    }))
    await page.route('**/api/conversations/gallery', route => route.fulfill({json:{
        id:'gallery',title:'Samples',create_time:1700000000,update_time:1700000000,
        message_count:1,tags:[],is_favorite:false,model:'test',
        messages:[{id:'sample',role:'assistant',create_time:1700000000,content:'Charts',attachments:[],segments}],
    }}))
    await page.goto('/conversation/gallery')
    const gallery = page.getByRole('region',{name:'Gallery'})
    const explorer = page.getByRole('region',{name:'Explorer'})
    await gallery.getByRole('button',{name:'Previous chart'}).click()
    await expect(gallery.getByRole('img')).toHaveAttribute('alt','Sample 22')
    await gallery.getByRole('button',{name:'Next chart'}).click()
    await expect(gallery.getByText('Explanation 1',{exact:true})).toBeVisible()
    await explorer.getByRole('combobox').selectOption('5')
    await expect(explorer.getByRole('img')).toHaveAttribute('alt','Sample 6')
    await expect(gallery.getByRole('img')).toHaveAttribute('alt','Sample 1')
    await explorer.getByRole('button', {name: 'Chart options'}).click()
    await page.getByRole('menuitem',{name:'View saved application source'}).click()
    await expect(explorer.locator('pre')).toHaveText(segments[1].source)
    await expect(page).not.toHaveTitle('Executed')
})
