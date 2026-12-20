import { render, screen, fireEvent } from '@testing-library/react'
import { expect, it, vi } from 'vitest'
import { DateBrowsePeriodNav } from '@/components/search/DateBrowsePeriodNav'

it('navigates to the dates supplied by the calendar and switches period unit', () => {
    const onNavigate = vi.fn()
    const onUnitChange = vi.fn()
    render(<DateBrowsePeriodNav unit="week" previous="2026-05-03" next="2026-05-17"
        onNavigate={onNavigate} onUnitChange={onUnitChange} />)
    fireEvent.click(screen.getByRole('button', { name: 'Previous week' }))
    fireEvent.click(screen.getByRole('button', { name: 'Next week' }))
    fireEvent.click(screen.getByRole('button', { name: 'Month' }))
    expect(onNavigate.mock.calls).toEqual([['2026-05-03'], ['2026-05-17']])
    expect(onUnitChange).toHaveBeenCalledWith('month')
})
