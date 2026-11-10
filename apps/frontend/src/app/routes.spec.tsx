import { QueryClientProvider } from '@tanstack/react-query'
import { render, screen, waitFor, within } from '@testing-library/react'
import { createMemoryRouter, type RouteObject } from 'react-router'

import App from '@/app/app'
import { routes } from '@/app/routes'
import { createQueryClient } from '@/lib/query-client'
import { ErrorPage } from '@/pages/error-page'
import { simulationFixture } from '@/test-fixtures/simulation'

const renderApp = (router: ReturnType<typeof createMemoryRouter>) => {
  const queryClient = createQueryClient()

  queryClient.setDefaultOptions({ queries: { retry: false } })

  return render(
    <QueryClientProvider client={queryClient}>
      <App router={router} />
    </QueryClientProvider>,
  )
}

const renderAt = (path: string) =>
  renderApp(createMemoryRouter(routes, { initialEntries: [path] }))

const mockFetch = (status: number, body: unknown) =>
  vi.stubGlobal(
    'fetch',
    vi.fn(async (input) => {
      const path = String(input).split('?')[0]

      if (path === '/api/simulate') return Response.json(simulationFixture)

      if (path === '/api/materials') {
        return Response.json(body, { status })
      }

      return Response.json(
        path === '/api/supermarket'
          ? { area_m2: 0, depth_m: 1, layout: [], positions: 0, width_m: 1 }
          : [],
      )
    }),
  )

describe('routes', () => {
  it('highlights the AMR request with negative slack', async () => {
    renderAt('/amr')

    const badge = await screen.findByText('Riziko zastavenia linky')
    expect(badge.closest('tr')?.className).toContain('bg-destructive/10')
    expect(badge.closest('tr')?.textContent).toContain('−02:00')
  })
  beforeEach(() => {
    window.localStorage.clear()
    mockFetch(200, [])
  })

  afterEach(() => {
    vi.unstubAllGlobals()
    vi.restoreAllMocks()
  })

  it.each([
    ['/', 'Prehľad'],
    ['/layout', 'Layout supermarketu'],
    ['/simulation', 'Týždenná simulácia'],
    ['/changeover', 'Prestavba'],
    ['/amr', 'AMR požiadavky'],
    ['/copilot', 'Logistický copilot'],
  ])('renders %s', (path, title) => {
    renderAt(path)

    expect(screen.getByRole('heading', { level: 2, name: title })).toBeTruthy()
  })

  // Every former placeholder route now renders its feature page.
  it.each([
    [
      '/simulation',
      () => screen.findByRole('region', { name: 'KPI simulácie' }),
    ],
    ['/changeover', () => screen.findByText('CO-01: 56 N2 → 56 C2')],
    ['/amr', () => screen.findByText('Riziko zastavenia linky')],
    ['/copilot', () => screen.findByText('Opýtajte sa logistického copilota')],
  ])('renders the feature page at %s', async (path, content) => {
    renderAt(path)

    expect(await content()).toBeTruthy()
    await waitFor(() => expect(screen.queryByRole('status')).toBeNull())
    expect(screen.queryByRole('alert')).toBeNull()
  })

  it('shows navigation to every page and marks the active one', () => {
    renderAt('/amr')

    const nav = screen.getByRole('navigation', { name: 'Hlavná navigácia' })
    const links = within(nav).getAllByRole('link')

    expect(links.map((link) => link.getAttribute('href'))).toEqual([
      '/',
      '/layout',
      '/simulation',
      '/changeover',
      '/amr',
      '/copilot',
    ])
    expect(within(nav).getByRole('link', { name: 'AMR' }).className).toContain(
      'bg-primary',
    )
  })

  it('renders a not-found page for unknown paths', () => {
    renderAt('/does-not-exist')

    expect(
      screen.getByRole('heading', { name: 'Stránka sa nenašla' }),
    ).toBeTruthy()
  })

  it('shows a friendly message when a page crashes', () => {
    vi.spyOn(console, 'error').mockImplementation(() => undefined)

    const Crash = () => {
      throw new Error('boom')
    }
    const crashingRoutes: RouteObject[] = [
      { path: '/', element: <Crash />, errorElement: <ErrorPage /> },
    ]

    renderApp(createMemoryRouter(crashingRoutes))

    expect(screen.getByRole('alert').textContent).toContain('Niečo sa pokazilo')
  })

  it('shows a toast when an API request fails', async () => {
    mockFetch(500, { detail: 'boom' })

    renderAt('/')

    expect(await screen.findByText('Požiadavka na server zlyhala')).toBeTruthy()
    expect(screen.getByText('Server odpovedal stavom 500.')).toBeTruthy()
  })
})
