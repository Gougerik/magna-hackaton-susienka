import { useCallback } from 'react'

import {
  type AmrRequest,
  type ChangeoverWindow,
  type SimEvent,
  simulate,
  type SimulateRequest,
  type SimulationResult,
} from '@magna/queries'
import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { useSearchParams } from 'react-router'
import { useTranslations } from 'use-intl'

import { changedParams, useDashboardParams } from '@/lib/dashboard-params'
import { DAY_S, durationParts } from '@/lib/formatters'

export const DEFAULT_SCENARIO_ID = 'standard'

export const SCENARIO_PARAM = 'scenario'

/** Scenario in `?scenario=` (default: standard plan) and a setter that keeps other params. */
export const useScenarioId = () => {
  const [searchParams, setSearchParams] = useSearchParams()
  const scenarioId = searchParams.get(SCENARIO_PARAM) ?? DEFAULT_SCENARIO_ID
  const setScenarioId = useCallback(
    (id: string) =>
      setSearchParams((current) => {
        const next = new URLSearchParams(current)

        next.set(SCENARIO_PARAM, id)

        return next
      }),
    [setSearchParams],
  )

  return [scenarioId, setScenarioId] as const
}

/**
 * Week simulation as a cached query: the same request is computed once and shared by
 * every page (POST, so orval generated only a mutation). A plan upload invalidates it.
 */
export const useSimulationQuery = (
  body: SimulateRequest,
  { keepPrevious = false, skipErrorToast = false } = {},
) =>
  useQuery({
    queryKey: ['/api/simulate', body],
    queryFn: ({ signal }) => simulate(body, { signal }),
    staleTime: Infinity,
    // Dashboard KPI keeps the last value while a parameter edit recalculates.
    placeholderData: keepPrevious ? keepPreviousData : undefined,
    meta: { skipErrorToast },
  })

/**
 * Runs the week simulation for the scenario in `?scenario=`. Dashboard fields the user
 * changed override the scenario params; untouched ones leave the scenario as it is.
 */
export const useSimulationRun = () => {
  const [scenarioId] = useScenarioId()
  const params = changedParams(useDashboardParams().params)
  const { data, error, isError, isPending, refetch } = useSimulationQuery({
    scenario_id: scenarioId,
    ...(Object.keys(params).length ? { params } : {}),
  })

  return {
    data,
    error,
    isError,
    isLoading: isPending,
    retry: () => void refetch(),
    scenarioId,
  }
}

/** Sample index whose time is the latest one ≤ `t`. */
export const sampleIndexAt = (t_s: number[], t: number) => {
  let index = 0

  while (index + 1 < t_s.length && t_s[index + 1] <= t) index += 1

  return index
}

// Request lifecycle at time t: created → (dispatched) → delivered.
export const isOpenAt = (request: AmrRequest, t: number) =>
  request.created_s <= t && (request.delivered_s ?? Infinity) > t

const isInTransitAt = (request: AmrRequest, t: number) =>
  (request.dispatched_s ?? Infinity) <= t &&
  (request.delivered_s ?? Infinity) > t

export type KpisAt = {
  stockouts: number
  minSlackS: number | null
  openRequests: number
  inTransit: number
}

/** KPIs up to / at time `t`; the week totals stay in `result.kpis`. */
export const kpisAt = (result: SimulationResult, t: number): KpisAt => {
  const created = result.requests.filter((request) => request.created_s <= t)

  return {
    stockouts: result.events.filter(
      (event) => event.kind === 'stockout' && event.t_s <= t,
    ).length,
    minSlackS: created.length
      ? Math.min(...created.map((request) => request.slack_s))
      : null,
    openRequests: result.requests.filter((request) => isOpenAt(request, t))
      .length,
    inTransit: result.requests.filter((request) => isInTransitAt(request, t))
      .length,
  }
}

// Request events belong to the AMR queue; the event list shows the line and stock.
const LISTED_EVENT_KINDS = new Set<SimEvent['kind']>([
  'changeover_prep',
  'changeover_start',
  'changeover_end',
  'delivery',
  'stockout',
  'shift_start',
  'shift_end',
])

/** Line / stock events inside the sample interval `[t_s[i], t_s[i] + sample_s)`. */
export const eventsInSample = (result: SimulationResult, index: number) => {
  const from = result.t_s[index] ?? 0
  const to = from + result.sample_s

  return result.events.filter(
    (event) =>
      LISTED_EVENT_KINDS.has(event.kind) && event.t_s >= from && event.t_s < to,
  )
}

export type MaterialAt = {
  material: string
  family: string
  min: number
  stock: number
  timeToStockoutS: number
  /** Time to stock-out reaches the end of the simulated week */
  beyondHorizon: boolean
  belowMin: boolean
}

/** Stock and time-to-stockout of every material at sample `index`, most urgent first. */
export const materialsAt = (
  result: SimulationResult,
  index: number,
): MaterialAt[] => {
  const t = result.t_s[index] ?? 0

  return result.series
    .map((series) => {
      const stock = series.stock[index] ?? 0
      const timeToStockoutS = series.time_to_stockout_s[index] ?? 0

      return {
        material: series.material,
        family: series.family,
        min: series.min,
        stock,
        timeToStockoutS,
        beyondHorizon: t + timeToStockoutS >= result.horizon_s,
        belowMin: stock < series.min,
      }
    })
    .sort((a, b) => a.timeToStockoutS - b.timeToStockoutS)
}

/** Materials with the lowest time to stock-out over the week – charted by default. */
export const mostCriticalMaterials = (
  result: SimulationResult,
  count = 3,
): string[] =>
  result.series
    .map((series) => ({
      material: series.material,
      // Samples whose stock lasts to the end of the week say nothing about urgency
      // (the last sample is 0 for every material, at the horizon).
      lowest: Math.min(
        ...series.time_to_stockout_s.filter(
          (ttso, index) => (result.t_s[index] ?? 0) + ttso < result.horizon_s,
        ),
      ),
    }))
    .sort((a, b) => a.lowest - b.lowest)
    .slice(0, count)
    .map(({ material }) => material)

export type DaySegment = { day: number; from_s: number; to_s: number }

/** Splits `[start_s, end_s)` at midnights – one Gantt row per day. */
export const splitByDay = (start_s: number, end_s: number): DaySegment[] => {
  const segments: DaySegment[] = []
  let from = start_s

  while (from < end_s) {
    const day = Math.floor(from / DAY_S)
    const to = Math.min(end_s, (day + 1) * DAY_S)

    segments.push({ day, from_s: from - day * DAY_S, to_s: to - day * DAY_S })
    from = to
  }

  return segments
}

/** AMR requests that deliver new / remove old material for a changeover. */
export const changeoverRequests = (
  result: SimulationResult,
  changeover: ChangeoverWindow,
) =>
  result.requests
    .filter(
      (request) =>
        request.changeover_id === changeover.id ||
        changeover.request_ids.includes(request.id),
    )
    .sort((a, b) => a.created_s - b.created_s)

/** Latest delivery of the given requests, `null` while any is undelivered. */
export const lastDelivery = (requests: AmrRequest[]) =>
  requests.length &&
  requests.every((request) => typeof request.delivered_s === 'number')
    ? Math.max(...requests.map((request) => request.delivered_s ?? 0))
    : null

/** Seconds → "5 min" / "2 h 15 min" / "3 d 4 h" (negative values get a minus sign). */
export const useFormatDuration = () => {
  const t = useTranslations('duration')

  return useCallback(
    (seconds: number) => {
      const parts = durationParts(seconds)
      const { unit, ...values } = parts
      const text = t(unit, values)

      return seconds < 0 && Math.round(-seconds / 60) > 0 ? `−${text}` : text
    },
    [t],
  )
}

const LOCATION_KEYS: Record<string, string> = {
  'Existing SM': 'existingSm',
  'Line-2 SM': 'line2Sm',
  'Changeover zone': 'changeoverZone',
  'Line side': 'lineSide',
}

/** Engine location id ("Line-2 SM") → UI name; unknown ids are shown as they are. */
export const useLocationName = () => {
  const t = useTranslations('locations')

  return useCallback(
    (location: string) =>
      location in LOCATION_KEYS ? t(LOCATION_KEYS[location]) : location,
    [t],
  )
}
