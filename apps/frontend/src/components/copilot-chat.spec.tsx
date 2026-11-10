import { QueryClientProvider } from '@tanstack/react-query'
import { fireEvent, render, screen, within } from '@testing-library/react'
import { IntlProvider } from 'use-intl'

import enMessages from '../../messages/en.json'

import { CopilotChat } from '@/components/copilot-chat'
import { createQueryClient } from '@/lib/query-client'

const answer = {
  answer: 'G4 (2_56) has the lowest slack.',
  tool_calls: [
    {
      name: 'get_material_policy',
      arguments: { material: 'G4 (2_56)' },
      result: { id: 'G4 (2_56)', min: 162, max: 486, safety_stock: 3.34 },
    },
  ],
}

const jsonResponse = (status: number, body: unknown) =>
  Response.json(body, {
    status,
    headers: { 'content-type': 'application/json' },
  })

const renderChat = () => {
  const queryClient = createQueryClient()

  return render(
    <QueryClientProvider client={queryClient}>
      <IntlProvider locale="en" messages={enMessages}>
        <CopilotChat />
      </IntlProvider>
    </QueryClientProvider>,
  )
}

const sentBody = (call: number) =>
  JSON.parse(vi.mocked(fetch).mock.calls[call][1]?.body as string)

describe('CopilotChat', () => {
  afterEach(() => {
    vi.unstubAllGlobals()
  })

  it('sends a suggested question and shows the answer with tool calls', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => jsonResponse(200, answer)),
    )
    renderChat()

    fireEvent.click(screen.getByRole('button', { name: 'Why is G4 critical?' }))

    expect(screen.getByRole('status').textContent).toContain('thinking')
    expect(await screen.findByText(answer.answer)).toBeTruthy()
    expect(sentBody(0)).toEqual({
      message: 'Why is G4 critical?',
      history: [],
      locale: 'en',
    })

    const toggle = screen.getByRole('button', { name: '1 engine call' })

    expect(toggle.getAttribute('aria-expanded')).toBe('false')
    fireEvent.click(toggle)
    expect(screen.getByText('get_material_policy')).toBeTruthy()
    expect(screen.getByText('486')).toBeTruthy()
    expect(screen.getByText('3.34')).toBeTruthy()
    expect(screen.queryByText('G4 (2_56)', { selector: 'dd' })).toBeNull()
  })

  it('sends the conversation history with the next message', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => jsonResponse(200, answer)),
    )
    renderChat()

    fireEvent.click(screen.getByRole('button', { name: 'What if 60 JPH?' }))
    await screen.findByText(answer.answer)

    fireEvent.change(screen.getByLabelText('Message to the copilot'), {
      target: { value: 'And with 2 AMRs?' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Send' }))
    await screen.findAllByText(answer.answer)

    expect(sentBody(1)).toEqual({
      message: 'And with 2 AMRs?',
      history: [
        { role: 'user', content: 'What if 60 JPH?' },
        { role: 'assistant', content: answer.answer },
      ],
      locale: 'en',
    })
  })

  it('shows a friendly offline message on 503 without a toast', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => jsonResponse(503, { detail: 'LLM unreachable' })),
    )
    renderChat()

    fireEvent.click(
      screen.getByRole('button', { name: 'What if AMR delay 5 min?' }),
    )

    const alert = await screen.findByRole('alert')

    expect(within(alert).getByText('Copilot is offline')).toBeTruthy()
    expect(screen.queryByText('Request to the server failed')).toBeNull()
  })

  it('shows a generic error on other failures and keeps the question', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => jsonResponse(500, { detail: 'boom' })),
    )
    renderChat()

    fireEvent.click(screen.getByRole('button', { name: 'Why is G4 critical?' }))

    const alert = await screen.findByRole('alert')

    expect(within(alert).getByText(enMessages.copilot.errorTitle)).toBeTruthy()
    expect(screen.queryByText('Copilot is offline')).toBeNull()
    // Suggestion button + the user's message stay on screen.
    expect(screen.getAllByText('Why is G4 critical?')).toHaveLength(2)
  })

  it('starts empty with the suggested questions', () => {
    vi.stubGlobal('fetch', vi.fn())
    renderChat()

    expect(screen.getByText(enMessages.copilot.emptyTitle)).toBeTruthy()
    for (const question of Object.values(enMessages.copilot.suggestions)) {
      expect(screen.getByRole('button', { name: question })).toBeTruthy()
    }
    expect(fetch).not.toHaveBeenCalled()
  })
})
