import { fireEvent, render, screen, within } from '@testing-library/react'
import { IntlProvider } from 'use-intl'
import { describe, expect, it } from 'vitest'

import enMessages from '../../messages/en.json'
import skMessages from '../../messages/sk.json'

import { ChangeoverView } from '@/components/changeover-view'
import { simulationFixture } from '@/test-fixtures/simulation'

const renderView = (result = simulationFixture) =>
  render(
    <IntlProvider locale="en" messages={enMessages} timeZone="UTC">
      <ChangeoverView result={result} />
    </IntlProvider>,
  )

describe('ChangeoverView', () => {
  it('shows before / during / after of the first changeover', () => {
    renderView()

    const detail = screen
      .getByText('CO-01: 56 N2 → 56 C2')
      .closest('[data-slot="card"]') as HTMLElement

    expect(
      within(detail).getByText('Mon 01:15 (15 min before the changeover)'),
    ).toBeTruthy()
    expect(within(detail).getByText('Mon 01:22 (1 request)')).toBeTruthy()
    expect(
      within(detail).getByText('Mon 01:30 – Mon 01:50 (20 min)'),
    ).toBeTruthy()
    expect(within(detail).getByText('OS1')).toBeTruthy()
    expect(within(detail).getByText('5 min')).toBeTruthy()
    expect(within(detail).getByText('Mon 01:57 (1 request)')).toBeTruthy()
  })

  it('lists the related AMR requests after clicking a changeover', () => {
    renderView({
      ...simulationFixture,
      changeovers: [
        { ...simulationFixture.changeovers[0], id: 'CO-00', request_ids: [] },
        simulationFixture.changeovers[0],
      ],
      requests: simulationFixture.requests.map((request) =>
        request.changeover_id ? request : { ...request, changeover_id: null },
      ),
    })

    expect(screen.getByText('Related AMR requests (0)')).toBeTruthy()

    fireEvent.click(
      screen.getAllByRole('button', {
        name: 'Changeover 56 N2 → 56 C2 at Mon 01:30',
      })[1],
    )

    expect(screen.getByText('Related AMR requests (2)')).toBeTruthy()

    const rows = within(screen.getByRole('table')).getAllByRole('row')

    expect(
      rows.map((row) => (row as HTMLTableRowElement).cells[1]?.textContent),
    ).toEqual(['Reason', 'New material', 'Old material / empties'])
  })

  it('names the request route in the UI language', () => {
    render(
      <IntlProvider locale="sk" messages={skMessages} timeZone="UTC">
        <ChangeoverView result={simulationFixture} />
      </IntlProvider>,
    )

    expect(screen.getByText('Existujúci SM → Prestavbová zóna')).toBeTruthy()
    expect(screen.getByText('SM linky 2 → Existujúci SM')).toBeTruthy()
  })

  it('says when the plan has no changeover', () => {
    renderView({ ...simulationFixture, changeovers: [] })

    expect(
      screen.getByText('The plan has no changeover in this week.'),
    ).toBeTruthy()
  })
})
