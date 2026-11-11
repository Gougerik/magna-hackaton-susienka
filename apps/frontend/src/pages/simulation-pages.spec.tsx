import { QueryClientProvider } from '@tanstack/react-query'
import {
  fireEvent,
  render,
  screen,
  waitFor,
  within,
} from '@testing-library/react'
import { createMemoryRouter } from 'react-router'

import App from '@/app/app'
import { routes } from '@/app/routes'
import { formatWeekTime } from '@/lib/formatters'
import { createQueryClient } from '@/lib/query-client'
import { simulationFixture } from '@/test-fixtures/simulation'

type SimulateMode = 'pending' | 'error' | 'ok'

const simulateBodies: unknown[] = []

// `/api/simulate` answers per `mode`; every other endpoint returns an empty result.
const mockFetch = (mode: { current: SimulateMode }) =>
  vi.stubGlobal(
    'fetch',
    vi.fn(async (input, init?: RequestInit) => {
      const path = String(input).split('?')[0]

      if (path !== '/api/simulate') {
        return Response.json(
          path === '/api/supermarket'
            ? { area_m2: 0, depth_m: 1, layout: [], positions: 0, width_m: 1 }
            : [],
        )
      }

      simulateBodies.push(JSON.parse(String(init?.body ?? '{}')))

      if (mode.current === 'pending') return new Promise<Response>(() => {})
      if (mode.current === 'error') {
        return Response.json({ detail: 'boom' }, { status: 500 })
      }

      return Response.json(simulationFixture)
    }),
  )

const renderAt = (path: string) => {
  const queryClient = createQueryClient()

  queryClient.setDefaultOptions({ queries: { retry: false } })

  return render(
    <QueryClientProvider client={queryClient}>
      <App router={createMemoryRouter(routes, { initialEntries: [path] })} />
    </QueryClientProvider>,
  )
}

const pages = [
  {
    path: '/simulation',
    // Slider value (Monday 00:00) is the data marker of the simulation page.
    data: () => screen.findByText(formatWeekTime(0, 'sk', 'long')),
  },
  {
    path: '/changeover',
    data: () => screen.findByText('CO-01: 56 N2 → 56 C2'),
  },
  {
    path: '/amr',
    data: () => screen.findByText('Riziko zastavenia linky'),
  },
]

describe('simulation pages', () => {
  const mode = { current: 'ok' as SimulateMode }

  beforeEach(() => {
    window.localStorage.clear()
    simulateBodies.length = 0
    mode.current = 'ok'
    mockFetch(mode)
  })

  afterEach(() => {
    vi.unstubAllGlobals()
  })

  it.each(pages)('$path shows the loading state', async ({ path }) => {
    mode.current = 'pending'

    renderAt(path)

    expect((await screen.findByRole('status')).textContent).toBe(
      'Prebieha týždenná simulácia…',
    )
  })

  it.each(pages)(
    '$path shows an error and recovers on retry',
    async ({ path, data }) => {
      mode.current = 'error'

      renderAt(path)

      expect((await screen.findByRole('alert')).textContent).toBe(
        'Simuláciu sa nepodarilo spustiť.',
      )

      mode.current = 'ok'
      fireEvent.click(screen.getByRole('button', { name: 'Skúsiť znova' }))

      expect(await data()).toBeTruthy()
    },
  )

  it.each(pages)(
    '$path renders the simulation result',
    async ({ path, data }) => {
      renderAt(path)

      expect(await data()).toBeTruthy()
      expect(simulateBodies).toEqual([{ scenario_id: 'standard' }])
    },
  )

  it('runs the scenario from the URL', async () => {
    renderAt('/changeover?scenario=amr_delay')

    await screen.findByText('CO-01: 56 N2 → 56 C2')

    expect(simulateBodies).toEqual([{ scenario_id: 'amr_delay' }])
  })

  it.each(pages)('$path offers the scenario select', async ({ path, data }) => {
    renderAt(path)

    await data()

    expect(screen.getByRole('combobox', { name: 'Scenár' })).toBeTruthy()
  })

  it('keeps the scenario between pages and simulates it only once', async () => {
    renderAt('/simulation?scenario=amr_delay')

    await screen.findByText(formatWeekTime(0, 'sk', 'long'))

    const nav = screen.getByRole('navigation')
    const amr = within(nav).getByRole('link', { name: 'AMR' })

    expect(amr.getAttribute('href')).toBe('/amr?scenario=amr_delay')
    expect(
      within(nav).getByRole('link', { name: 'Prehľad' }).getAttribute('href'),
    ).toBe('/')

    fireEvent.click(amr)

    expect(await screen.findByText('Riziko zastavenia linky')).toBeTruthy()
    expect(simulateBodies).toEqual([{ scenario_id: 'amr_delay' }])
  })

  it('simulates with the parameters changed on the dashboard', async () => {
    renderAt('/')

    fireEvent.change(
      await screen.findByRole('spinbutton', { name: 'Rýchlosť linky (JPH)' }),
      { target: { value: '70' } },
    )
    await waitFor(() =>
      expect(simulateBodies).toContainEqual(
        expect.objectContaining({
          params: expect.objectContaining({ jph: 70 }),
        }),
      ),
    )
    fireEvent.click(
      within(screen.getByRole('navigation')).getByRole('link', {
        name: 'Simulácia',
      }),
    )

    await screen.findByText(formatWeekTime(0, 'sk', 'long'))
    // only the changed field; the other scenario params stay in force
    expect(simulateBodies).toContainEqual({
      scenario_id: 'standard',
      params: { jph: 70 },
    })
  })

  it('moving the slider changes the shown time and KPIs', async () => {
    renderAt('/simulation')

    const time = await screen.findByTestId('simulation-time')
    const kpis = screen.getByRole('region', { name: 'KPI simulácie' })

    expect(time.textContent).toBe(formatWeekTime(0, 'sk', 'long'))
    expect(within(kpis).getByText('10 min')).toBeTruthy()

    fireEvent.keyDown(screen.getByRole('slider'), { key: 'ArrowRight' })

    expect(time.textContent).toBe(formatWeekTime(3600, 'sk', 'long'))
    expect(within(kpis).getByText('−2 min').className).toContain(
      'text-destructive',
    )
  })
})
