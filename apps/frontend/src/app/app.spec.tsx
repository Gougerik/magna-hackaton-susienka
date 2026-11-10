import { QueryClientProvider } from '@tanstack/react-query'
import { render, screen } from '@testing-library/react'

import App from '@/app/app'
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
]

describe('App', () => {
  beforeEach(() => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async () =>
        Response.json(materials, {
          headers: { 'content-type': 'application/json' },
        }),
      ),
    )
  })

  afterEach(() => {
    vi.unstubAllGlobals()
  })

  it('renders the title and materials from the generated client', async () => {
    render(
      <QueryClientProvider client={createQueryClient()}>
        <App />
      </QueryClientProvider>,
    )

    expect(
      screen.getByRole('heading', { name: 'Intelligent logistic supermarket' }),
    ).toBeTruthy()
    expect(
      await screen.findByText(/IS2 \(2_56\) · min 24 · max 72/),
    ).toBeTruthy()
    expect(fetch).toHaveBeenCalledWith(
      '/api/materials',
      expect.objectContaining({ method: 'GET' }),
    )
  })
})
