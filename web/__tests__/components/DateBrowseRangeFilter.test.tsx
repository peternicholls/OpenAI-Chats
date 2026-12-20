import { fireEvent, render, screen } from '@testing-library/react'
import { expect, it, vi } from 'vitest'
import { DateBrowseRangeFilter } from '@/components/search/DateBrowseRangeFilter'

it('applies one or both inclusive bounds, rejects reversed dates, and clears', () => {
    const apply = vi.fn()
    render(<DateBrowseRangeFilter range={{}} onChange={apply} />)
    const start = screen.getByLabelText('Start date')
    const end = screen.getByLabelText('End date')
    const submit = screen.getByRole('button', { name: 'Apply range' })

    fireEvent.change(end, { target: { value: '2026-05-14' } })
    fireEvent.click(submit)
    expect(apply).toHaveBeenLastCalledWith({ rangeEnd: '2026-05-14' })
    fireEvent.change(start, { target: { value: '2026-05-15' } })
    fireEvent.click(submit)
    expect(screen.getByRole('alert')).toHaveTextContent(/on or before/i)
    expect(apply).toHaveBeenCalledTimes(1)
    fireEvent.change(start, { target: { value: '2026-05-14' } })
    fireEvent.click(submit)
    expect(apply).toHaveBeenLastCalledWith({ rangeStart: '2026-05-14', rangeEnd: '2026-05-14' })
    fireEvent.click(screen.getByRole('button', { name: 'Clear range' }))
    expect(apply).toHaveBeenLastCalledWith({})
    expect(start).toHaveValue('')
    expect(end).toHaveValue('')
})
