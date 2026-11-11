import type { SupermarketSummary } from '@magna/queries'
import { render } from '@testing-library/react'
import { IntlProvider } from 'use-intl'
import { describe, expect, it } from 'vitest'

import enMessages from '../../messages/en.json'

import { SupermarketLayoutSvg } from '@/components/supermarket-layout'

const summary: SupermarketSummary = {
  positions: 3,
  area_m2: 1.63,
  width_m: 1.26,
  depth_m: 1.29,
  amr_fleet: 1,
  amr_trips_per_h: 1,
  amr_cycle_s: 420,
  layout: [
    {
      x: 0,
      y: 0,
      width: 0.63,
      depth: 0.43,
      kind: 'full',
      material: 'IS2 (2_56)',
    },
    {
      x: 0.63,
      y: 0,
      width: 0.63,
      depth: 0.43,
      kind: 'empty',
      material: 'IS2 (2_56)',
    },
    {
      x: 0,
      y: 0.86,
      width: 0.63,
      depth: 0.43,
      kind: 'changeover',
    },
  ],
}

describe('SupermarketLayoutSvg', () => {
  it('matches the small scaled layout snapshot', () => {
    const { container } = render(
      <IntlProvider locale="en" messages={enMessages}>
        <SupermarketLayoutSvg
          layout={summary.layout}
          materials={[
            {
              id: 'IS2 (2_56)',
              family: 'IS2',
              demand_per_h: 30,
              lead_time_s: 420,
              lead_time_demand: 3.5,
              safety_stock: 2.3,
              min: 64,
              max: 192,
              pcs_per_stack: 64,
              stacks_full: 3,
              stacks_empty: 2,
              line_trigger: 5,
            },
          ]}
          summary={summary}
        />
      </IntlProvider>,
    )

    expect(container).toMatchSnapshot()
  })
})
