import { describe, expect, it } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { ThinkingBlock } from '@/components/conversations/ThinkingBlock'

describe('ThinkingBlock', () => {
    it.each([null, undefined, '   '])('keeps missing summaries static (%s)', summary => {
        render(<ThinkingBlock activityType="reasoning" summary={summary} />)
        expect(screen.getByText('Reasoning not available')).toBeVisible()
        expect(screen.getByTestId('thinking-block').querySelector('details, button, svg')).toBeNull()
    })

    it('keeps search activity independent of reasoning', () => {
        render(<ThinkingBlock activityType="search" />)
        expect(screen.getByText('Searched the web')).toBeVisible()
        expect(screen.queryByText(/Reasoning/)).toBeNull()
    })

    it('opens and closes an exported summary while preserving the search badge', async () => {
        const user = userEvent.setup()
        render(<ThinkingBlock activityType="both" summary="Checking sources" />)
        const summary = screen.getByText('Checking sources')
        expect(summary).not.toBeVisible()
        await user.click(screen.getByText('Reasoning'))
        expect(summary).toBeVisible()
        expect(screen.getByText('Searched the web')).toBeVisible()
        await user.click(screen.getByText('Reasoning'))
        expect(summary).not.toBeVisible()
    })
})
