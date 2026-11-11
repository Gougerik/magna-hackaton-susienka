import { QueryClientProvider } from '@tanstack/react-query'
import {
  act,
  fireEvent,
  render,
  screen,
  waitFor,
  within,
} from '@testing-library/react'
import { createMemoryRouter } from 'react-router'

import App from '@/app/app'
import { routes } from '@/app/routes'
import { LOCALE_STORAGE_KEY } from '@/lib/locale'
import { createQueryClient } from '@/lib/query-client'
import { simulationFixture } from '@/test-fixtures/simulation'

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
    line_trigger: 5,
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
    line_trigger: 5,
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

const slots = [
  {
    id: 'slot-IS2',
    kind: 'family',
    family: 'IS2',
    material: 'IS2 (2_56)',
    next_material: 'IS2 (2_34)',
    variant: '56 N2',
    stacks: 1,
    distance_m: 200,
  },
  {
    id: 'slot-G4',
    kind: 'family',
    family: 'G4',
    material: 'G4 (M2)',
    stacks: 1,
    distance_m: 200,
  },
  ...[
    'IS1',
    'OS1',
    'OS2',
    'GRev',
    'G1',
    'G2/Rev',
    'G3',
    'G3-5/7',
    'G5',
    'G6',
    'G7',
  ].map((family) => ({
    id: `slot-${family}`,
    kind: 'family',
    family,
    material: null,
    stacks: 0,
    distance_m: 200,
  })),
  {
    id: 'changeover',
    kind: 'changeover',
    next_variant: '34 M2',
    stacks: 8,
    distance_m: 200,
  },
]

const renderApp = () =>
  render(
    <QueryClientProvider client={createQueryClient()}>
      <App router={createMemoryRouter(routes)} />
    </QueryClientProvider>,
  )

describe('App', () => {
  beforeEach(() => {
    window.localStorage.clear()
    vi.stubGlobal(
      'fetch',
      vi.fn(async (input) => {
        const path = String(input).split('?')[0]
        const responses = {
          '/api/plan/upload': {
            filename: 'plan.xlsx',
            variants: ['56 H2'],
            slots: 2,
            total_qty: 50,
            warnings: ['Sample warning'],
          },
          '/api/line-side': slots,
          '/api/simulate': simulationFixture,
          '/api/materials': materials,
          '/api/supermarket': supermarket,
        }

        return Response.json(responses[path as keyof typeof responses] ?? null)
      }),
    )
  })

  afterEach(() => {
    vi.unstubAllGlobals()
  })

  it('renders the calculation table from the generated client', async () => {
    renderApp()

    expect(
      screen.getByRole('heading', {
        name: 'Inteligentný logistický supermarket',
      }),
    ).toBeTruthy()
    expect(
      await screen.findByRole('heading', { name: 'Zásoby materiálu' }),
    ).toBeTruthy()
    expect(await screen.findByRole('cell', { name: 'IS2 (2_56)' })).toBeTruthy()
    expect(
      screen.getByRole('button', { name: 'Trigger linky' }).title,
    ).toContain('SM linky 2')
    expect(fetch).toHaveBeenCalledWith(
      expect.stringContaining('/api/materials'),
      expect.objectContaining({ method: 'GET' }),
    )
  })

  it('filters materials by family', async () => {
    renderApp()

    await screen.findByRole('cell', { name: 'IS2 (2_56)' })
    fireEvent.change(screen.getByLabelText('Materiálová rodina'), {
      target: { value: 'G4' },
    })

    expect(screen.getByRole('cell', { name: 'G4 (M2)' })).toBeTruthy()
    expect(screen.queryByRole('cell', { name: 'IS2 (2_56)' })).toBeNull()
  })

  it('truncates a long file name and keeps it in the tooltip', () => {
    const name = '7DCT_HDT - production plan weekly example.xlsx'
    renderApp()
    fireEvent.change(screen.getByLabelText('Týždenný plán (.xlsx)'), {
      target: { files: [new File(['test'], name)] },
    })

    const label = screen.getByText(name)
    expect(label.className).toContain('truncate')
    expect(label.getAttribute('title')).toBe(name)
  })

  it('shows the uploaded plan summary and warnings', async () => {
    renderApp()
    fireEvent.change(screen.getByLabelText('Týždenný plán (.xlsx)'), {
      target: { files: [new File(['test'], 'plan.xlsx')] },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Nahrať plán' }))

    expect(
      await screen.findByText(
        'Plán nahratý. Varianty: 56 H2. Intervaly: 2. Spolu kusov: 50.',
      ),
    ).toBeTruthy()
    expect(screen.getByText('Sample warning')).toBeTruthy()
  })

  it('shows family positions, changeover capacity and critical materials separately', async () => {
    renderApp()

    const kpis = within(
      screen.getByRole('region', { name: 'Kľúčové ukazovatele' }),
    )
    await kpis.findByText('8 štapľov')
    expect(
      kpis.getByText('Pozície pri linke').nextElementSibling?.textContent,
    ).toBe('13')
    expect(
      kpis.getByText('Prestavbová zóna').nextElementSibling?.textContent,
    ).toBe('8 štapľov')
    expect((await kpis.findByText(/v riziku/)).textContent).toBe(
      '1 v riziku · rezerva −2 min',
    )
    expect(fetch).toHaveBeenCalledWith(
      expect.stringContaining(`amr_speed_mps=${4 / 3.6}`),
      expect.objectContaining({ method: 'GET' }),
    )
  })

  it('sets AMR load and unload time from the handling field', async () => {
    renderApp()
    await screen.findByRole('cell', { name: 'IS2 (2_56)' })

    const speed = screen.getByRole<HTMLInputElement>('spinbutton', {
      name: 'Rýchlosť AMR (m/s)',
    })

    // 4 km/h is shown rounded; the request still carries the full value.
    expect(speed.value).toBe('1.111')

    fireEvent.change(
      screen.getByRole('spinbutton', { name: 'Čas manipulácie (s)' }),
      { target: { value: '45' } },
    )

    await waitFor(() =>
      expect(fetch).toHaveBeenCalledWith(
        expect.stringMatching(/amr_load_s=45.*amr_unload_s=45/),
        expect.objectContaining({ method: 'GET' }),
      ),
    )
  })

  it('keeps the last valid JPH when the field is cleared', async () => {
    renderApp()
    await screen.findByRole('cell', { name: 'IS2 (2_56)' })

    const jph = screen.getByRole<HTMLInputElement>('spinbutton', {
      name: 'Rýchlosť linky (JPH)',
    })
    const fetchMock = vi.mocked(fetch)
    const requestCount = fetchMock.mock.calls.length
    vi.useFakeTimers()

    try {
      fireEvent.change(jph, { target: { value: '' } })
      expect(jph.value).toBe('')
      await act(() => vi.advanceTimersByTimeAsync(350))
      expect(fetchMock).toHaveBeenCalledTimes(requestCount)

      fireEvent.blur(jph)
      expect(jph.value).toBe('55')
    } finally {
      vi.useRealTimers()
    }
  })

  it('switches the locale and remembers the selection', () => {
    renderApp()

    fireEvent.change(screen.getByLabelText('Jazyk'), {
      target: { value: 'en' },
    })

    expect(
      screen.getByRole('heading', { name: 'Intelligent logistic supermarket' }),
    ).toBeTruthy()
    expect(window.localStorage.getItem(LOCALE_STORAGE_KEY)).toBe('en')
  })

  it('shows material flow and variants for 13 family slots and the changeover zone', async () => {
    renderApp()
    fireEvent.change(screen.getByLabelText('Vzdialenosť AMR (m)'), {
      target: { value: '250' },
    })
    fireEvent.click(screen.getByRole('link', { name: 'Layout' }))

    await screen.findByText('AMR · 250 m')
    const flow = within(
      await screen.findByRole('img', { name: 'Tok materiálu na linku 2' }),
    )

    expect(flow.getByText('IS2 (2_56)')).toBeTruthy()
    expect(flow.getByText('G4 (M2)')).toBeTruthy()
    expect(flow.getByText('G1')).toBeTruthy()
    expect(flow.getByText('G2/Rev')).toBeTruthy()
    expect(flow.getByText('Aktívny: 56 N2')).toBeTruthy()
    expect(flow.queryByText('IS2 (2_34)')).toBeNull()
    expect(flow.getAllByText('Bez aktívneho materiálu')).toHaveLength(11)
    expect(flow.getAllByText('200 m · 0 štapľov/h')).toHaveLength(11)
    expect(flow.getByText('200 m · 2,29 štapľov/h')).toBeTruthy()
    expect(flow.getByText('Kapacita: 8 štapľov')).toBeTruthy()
    expect(flow.getByText('Nasleduje: 34 M2')).toBeTruthy()
    // long SVG labels are split into two <tspan> lines
    expect(
      flow.getByText(
        (_, element) =>
          element?.tagName === 'text' &&
          element.textContent === 'Návrat prázdnych štapľov',
      ),
    ).toBeTruthy()
  })
})
