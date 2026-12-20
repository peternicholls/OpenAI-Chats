import { render, screen, fireEvent } from '@testing-library/react'
import { expect, it, vi } from 'vitest'
import { DateSortControls } from '@/components/search/DateSortControls'

it.each([
    ['initiated_date', 'Initiated date'], ['updated_date', 'Last updated date'],
] as const)('labels %s and allows switching direction', (value, label) => {
    const onOrderChange = vi.fn()
    render(<DateSortControls fields={['initiated_date', 'updated_date']} value={value} order="desc"
        onChange={vi.fn()} onOrderChange={onOrderChange} />)
    expect(screen.getByRole('combobox', { name: 'Sort by' })).toHaveTextContent(label)
    fireEvent.click(screen.getByRole('button', { name: 'Sort ascending' }))
    expect(onOrderChange).toHaveBeenCalledWith('asc')
})
