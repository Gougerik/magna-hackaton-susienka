import { fireEvent, render, screen, within } from '@testing-library/react'
import { IntlProvider } from 'use-intl'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import enMessages from '../../messages/en.json'

import { SimulationView } from '@/components/simulation-view'
import { simulationFixture } from '@/test-fixtures/simulation'

const renderView = () =>
  render(
    <IntlProvider locale="en" messages={enMessages} timeZone="UTC">
      <SimulationView result={simulationFixture} />
    </IntlProvider>,
  )

describe('SimulationView', () => {
  beforeEach(() => {
    // Radix slider and Recharts measure their container.
    vi.stubGlobal(
      'ResizeObserver',
      class {
        observe() {}
        unobserve() {}
        disconnect() {}
      },
    )
  })

  afterEach(() => vi.unstubAllGlobals())

  it('moves through the week with the slider', () => {
    renderView()

    const kpis = screen.getByRole('region', { name: 'Simulation KPIs' })

    expect(screen.getByTestId('simulation-time').textContent).toBe(
      'Monday 00:00',
    )
    expect(within(kpis).getByText('10 min')).toBeTruthy()
    expect(screen.getByText('Delivery')).toBeTruthy()

    fireEvent.keyDown(screen.getByRole('slider'), { key: 'ArrowRight' })

    expect(screen.getByTestId('simulation-time').textContent).toBe(
      'Monday 01:00',
    )
    // REQ-0002 (slack −2 min) now counts into the lowest slack.
    expect(within(kpis).getByText('−2 min').className).toContain(
      'text-destructive',
    )
    expect(screen.getByText('Changeover start')).toBeTruthy()
    expect(screen.queryByText('Delivery')).toBeNull()
  })

  it('shows time to stock-out per material and toggles its chart', () => {
    renderView()

    const table = screen.getByRole('table', {
      name: enMessages.simulation.materials.title,
    })
    const rows = within(table).getAllByRole('row')

    expect(rows[1].textContent).toContain('G4 (2_56)')
    expect(rows[1].textContent).toContain('2 h 30 min')
    expect(
      screen.getByRole('img', { name: 'Stock of G4 (2_56) over the week' }),
    ).toBeTruthy()

    fireEvent.click(screen.getByRole('checkbox', { name: 'Chart G4 (2_56)' }))

    expect(
      screen.queryByRole('img', { name: 'Stock of G4 (2_56) over the week' }),
    ).toBeNull()
  })
})
