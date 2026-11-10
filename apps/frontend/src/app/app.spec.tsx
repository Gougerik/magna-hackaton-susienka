import { QueryClientProvider } from '@tanstack/react-query'
import { fireEvent, render, screen } from '@testing-library/react'

import App from '@/app/app'
import { LOCALE_STORAGE_KEY } from '@/lib/locale'
import { createQueryClient } from '@/lib/query-client'

const materials = [
  {
    id: 'IS2 (2_56)',
    family: 'IS2',
    demand_per_h: 55,
    lead_time_s: 420,
    lead_time_demand: 6.42,
    safety_stock: 1.66,
    min: 24,
    max: 72,
    pcs_per_stack: 24,
    stacks_full: 3,
    stacks_empty: 3,
  },
  {
    id: 'G4 (M2)',
    family: 'G4',
    demand_per_h: 4.5,
    lead_time_s: 420,
    lead_time_demand: 0.53,
    safety_stock: 0.34,
    min: 96,
    max: 288,
    pcs_per_stack: 96,
    stacks_full: 3,
    stacks_empty: 2,
  },
]

const supermarket = {
  positions: 3,
  area_m2: 1.63,
  width_m: 1.26,
  depth_m: 1.29,
  amr_fleet: 1,
  amr_trips_per_h: 1,
  amr_cycle_s: 420,
  layout: [],
}

describe('App', () => {
  beforeEach(() => {
    window.localStorage.clear()
    vi.stubGlobal(
      'fetch',
      vi.fn(async (input) =>
        Response.json(
          String(input).includes('/api/supermarket') ? supermarket : materials,
          {
            headers: { 'content-type': 'application/json' },
          },
        ),
      ),
    )
  })

  afterEach(() => {
    vi.unstubAllGlobals()
  })

  it('renders the calculation table from the generated client', async () => {
    render(
      <QueryClientProvider client={createQueryClient()}>
        <App />
      </QueryClientProvider>,
    )

    expect(
      screen.getByRole('heading', {
        name: 'Inteligentný logistický supermarket',
      }),
    ).toBeTruthy()
    expect(
      await screen.findByRole('heading', { name: 'Zásoby materiálu' }),
    ).toBeTruthy()
    expect(await screen.findByRole('cell', { name: 'IS2 (2_56)' })).toBeTruthy()
    expect(fetch).toHaveBeenCalledWith(
      expect.stringContaining('/api/materials'),
      expect.objectContaining({ method: 'GET' }),
    )
  })

  it('filters materials by family', async () => {
    render(
      <QueryClientProvider client={createQueryClient()}>
        <App />
      </QueryClientProvider>,
    )

    await screen.findByRole('cell', { name: 'IS2 (2_56)' })
    fireEvent.change(screen.getByLabelText('Materiálová rodina'), {
      target: { value: 'G4' },
    })

    expect(screen.getByRole('cell', { name: 'G4 (M2)' })).toBeTruthy()
    expect(screen.queryByRole('cell', { name: 'IS2 (2_56)' })).toBeNull()
  })

  it('switches the locale and remembers the selection', () => {
    render(
      <QueryClientProvider client={createQueryClient()}>
        <App />
      </QueryClientProvider>,
    )

    fireEvent.change(screen.getByLabelText('Jazyk'), {
      target: { value: 'en' },
    })

    expect(
      screen.getByRole('heading', { name: 'Intelligent logistic supermarket' }),
    ).toBeTruthy()
    expect(window.localStorage.getItem(LOCALE_STORAGE_KEY)).toBe('en')
  })
})
