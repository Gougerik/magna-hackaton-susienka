import { describe, expect, it } from 'vitest'

import { durationParts, formatWeekTime } from '@/lib/formatters'
import {
  changeoverRequests,
  eventsInSample,
  kpisAt,
  lastDelivery,
  materialsAt,
  mostCriticalMaterials,
  sampleIndexAt,
  splitByDay,
} from '@/lib/simulation'
import { simulationFixture as result } from '@/test-fixtures/simulation'

describe('simulation helpers', () => {
  it('formats seconds from week start as weekday and time', () => {
    expect(formatWeekTime(0, 'en')).toBe('Mon 00:00')
    expect(formatWeekTime(108_000 + 20 * 60, 'en')).toBe('Tue 06:20')
    expect(formatWeekTime(6 * 86_400 + 23 * 3600, 'en', 'long')).toBe(
      'Sunday 23:00',
    )
  })

  it('splits seconds into minutes, hours or days', () => {
    expect(durationParts(299)).toEqual({ unit: 'minutes', minutes: 5 })
    expect(durationParts(-8100)).toEqual({
      unit: 'hours',
      hours: 2,
      minutes: 15,
    })
    expect(durationParts(3 * 86_400 + 4 * 3600)).toEqual({
      unit: 'days',
      days: 3,
      hours: 4,
    })
  })

  it('finds the sample at or before a time', () => {
    expect(sampleIndexAt(result.t_s, 0)).toBe(0)
    expect(sampleIndexAt(result.t_s, 7199)).toBe(1)
    expect(sampleIndexAt(result.t_s, 99_999)).toBe(3)
  })

  it('derives KPIs at time t from events and requests', () => {
    expect(kpisAt(result, 0)).toEqual({
      stockouts: 0,
      minSlackS: 600,
      openRequests: 1,
      inTransit: 1,
    })
    // REQ-0002 is open and in transit with negative slack; stock-out at 7300 s.
    expect(kpisAt(result, 3800)).toEqual({
      stockouts: 0,
      minSlackS: -120,
      openRequests: 1,
      inTransit: 1,
    })
    expect(kpisAt(result, 7300).stockouts).toBe(1)
  })

  it('lists line and stock events of one sample, not request events', () => {
    expect(eventsInSample(result, 0).map((event) => event.kind)).toEqual([
      'delivery',
    ])
    expect(eventsInSample(result, 1).map((event) => event.kind)).toEqual([
      'changeover_prep',
      'changeover_start',
      'changeover_end',
    ])
  })

  it('orders materials by time to stock-out and flags stock below Min', () => {
    const rows = materialsAt(result, 2)

    expect(rows.map((row) => row.material)).toEqual(['G4 (2_56)', 'OS1 (N2)'])
    expect(rows[0]).toMatchObject({ stock: 120, belowMin: true })
    // 7200 s + 9000 s reaches the 10 800 s horizon.
    expect(rows[1].beyondHorizon).toBe(true)
    expect(mostCriticalMaterials(result, 1)).toEqual(['G4 (2_56)'])
  })

  it('ignores the end-of-week samples when picking critical materials', () => {
    const atHorizon = (material: string, ttso: number[]) => ({
      material,
      family: material,
      min: 1,
      max: 3,
      stock: ttso.map(() => 1),
      time_to_stockout_s: ttso,
    })
    const week = {
      ...result,
      horizon_s: 300,
      t_s: [0, 100, 300],
      series: [
        atHorizon('Safe', [300, 200, 0]),
        atHorizon('Urgent', [300, 50, 0]),
      ],
    }

    expect(mostCriticalMaterials(week, 1)).toEqual(['Urgent'])
  })

  it('splits a slot at midnight into one segment per day', () => {
    expect(splitByDay(80_000, 90_000)).toEqual([
      { day: 0, from_s: 80_000, to_s: 86_400 },
      { day: 1, from_s: 0, to_s: 3600 },
    ])
  })

  it('collects the AMR requests of a changeover', () => {
    const requests = changeoverRequests(result, result.changeovers[0])

    expect(requests.map((request) => request.reason)).toEqual([
      'changeover',
      'empty_return',
    ])
    expect(lastDelivery(requests)).toBe(7020)
    expect(lastDelivery([])).toBeNull()
  })
})
