import { fireEvent, render, screen, within } from '@testing-library/react'
import { IntlProvider } from 'use-intl'
import { describe, expect, it } from 'vitest'

import enMessages from '../../messages/en.json'

import { AmrQueue } from '@/components/amr-queue'
import { simulationFixture } from '@/test-fixtures/simulation'

const renderQueue = (atS?: number) =>
  render(
    <IntlProvider locale="en" messages={enMessages} timeZone="UTC">
      <AmrQueue atS={atS} requests={simulationFixture.requests} />
    </IntlProvider>,
  )

const materials = () =>
  within(screen.getByRole('table'))
    .getAllByRole('row')
    .slice(1)
    .map((row) => (row as HTMLTableRowElement).cells[0]?.textContent?.trim())

describe('AmrQueue', () => {
  it('orders the whole week by slack, not by the per-moment priority', () => {
    renderQueue()

    // priorities 1, 1, 2, 3 – slack −120, 180, 600 (older), 600 s
    expect(materials()).toEqual([
      'G4 (2_56) Line-stop risk',
      'OS1 (C2)',
      'G4 (2_56)',
      'OS1 (N2)',
    ])
    expect(screen.getByText('−2 min')).toBeTruthy()
    expect(
      screen.getByText('4 requests this week · 1 with line-stop risk'),
    ).toBeTruthy()
  })

  it('filters the week to line-stop risks', () => {
    renderQueue()

    fireEvent.click(screen.getByRole('button', { name: 'Risks only' }))

    expect(materials()).toEqual(['G4 (2_56) Line-stop risk'])
    expect(
      screen
        .getByRole('button', { name: 'Risks only' })
        .getAttribute('aria-pressed'),
    ).toBe('true')

    fireEvent.click(screen.getByRole('button', { name: 'All' }))

    expect(materials()).toHaveLength(4)
  })

  it('shows only open requests and no week summary at a moment', () => {
    renderQueue(3900)

    expect(materials()).toEqual(['G4 (2_56) Line-stop risk'])
    expect(screen.queryByRole('button', { name: 'Risks only' })).toBeNull()
  })
})
