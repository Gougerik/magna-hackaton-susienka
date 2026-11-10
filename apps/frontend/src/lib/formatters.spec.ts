import { describe, expect, it } from 'vitest'

import { formatDecimal, formatInteger } from '@/lib/formatters'

describe('formatters', () => {
  it('formats decimal calculation results for Slovak users', () => {
    expect(formatDecimal(5.2, 'sk')).toBe('5,20')
  })

  it('formats whole-stock values without a decimal part', () => {
    expect(formatInteger(192, 'en')).toBe('192')
  })
})
