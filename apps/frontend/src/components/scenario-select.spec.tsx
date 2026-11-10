import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { fireEvent, render, screen } from '@testing-library/react'
import { IntlProvider } from 'use-intl'

import messages from '../../messages/en.json'

import { ScenarioSelect } from '@/components/scenario-select'

it('renders all six translated scenarios from the API', async () => {
  const scrollIntoView = HTMLElement.prototype.scrollIntoView
  HTMLElement.prototype.scrollIntoView = vi.fn()
  vi.stubGlobal(
    'fetch',
    vi.fn(async () =>
      Response.json(
        [
          'standard',
          'mix_change',
          'changeover',
          'below_trigger',
          'amr_delay',
          'multi_critical',
        ].map((id) => ({ id })),
      ),
    ),
  )

  try {
    render(
      <QueryClientProvider client={new QueryClient()}>
        <IntlProvider locale="en" messages={messages}>
          <ScenarioSelect onChange={vi.fn()} value="standard" />
        </IntlProvider>
      </QueryClientProvider>,
    )

    await screen.findByText('Run the weekly plan at 55 JPH.')
    fireEvent.keyDown(screen.getByRole('combobox'), { key: 'ArrowDown' })
    expect(await screen.findAllByRole('option')).toHaveLength(6)
    expect(screen.getByRole('option', { name: 'AMR delay' })).toBeTruthy()
  } finally {
    HTMLElement.prototype.scrollIntoView = scrollIntoView
    vi.unstubAllGlobals()
  }
})
