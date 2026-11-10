import type { Locale } from '@/lib/locale'

const numberFormatter = (locale: Locale, maximumFractionDigits: number) =>
  new Intl.NumberFormat(locale, {
    maximumFractionDigits,
    minimumFractionDigits: maximumFractionDigits,
  })

export const formatDecimal = (value: number, locale: Locale) =>
  numberFormatter(locale, 2).format(value)

export const formatInteger = (value: number, locale: Locale) =>
  numberFormatter(locale, 0).format(value)

// Simulation times are seconds from Monday 00:00 of the planned week.
const WEEK_START_MS = Date.UTC(2024, 0, 1)

export const DAY_S = 86_400

const weekTimeFormatter = (locale: Locale, weekday: 'short' | 'long') =>
  new Intl.DateTimeFormat(locale, {
    weekday,
    hour: '2-digit',
    minute: '2-digit',
    hourCycle: 'h23',
    timeZone: 'UTC',
  })

/** `t_s` → "Mon 06:20" (`long`: "Monday 06:20"). */
export const formatWeekTime = (
  seconds: number,
  locale: Locale,
  weekday: 'short' | 'long' = 'short',
) =>
  weekTimeFormatter(locale, weekday).format(
    new Date(WEEK_START_MS + seconds * 1000),
  )

/** Day index → "Mon" / "Monday". */
export const formatWeekday = (
  day: number,
  locale: Locale,
  weekday: 'short' | 'long' = 'short',
) =>
  new Intl.DateTimeFormat(locale, { weekday, timeZone: 'UTC' }).format(
    new Date(WEEK_START_MS + day * DAY_S * 1000),
  )

export type DurationParts =
  | { unit: 'minutes'; minutes: number }
  | { unit: 'hours'; hours: number; minutes: number }
  | { unit: 'days'; days: number; hours: number }

/** Seconds → parts for the `duration.*` messages (sign handled by the caller). */
export const durationParts = (seconds: number): DurationParts => {
  const totalMinutes = Math.round(Math.abs(seconds) / 60)

  if (totalMinutes < 60) return { unit: 'minutes', minutes: totalMinutes }

  const totalHours = Math.floor(totalMinutes / 60)

  if (totalHours < 48) {
    return { unit: 'hours', hours: totalHours, minutes: totalMinutes % 60 }
  }

  return {
    unit: 'days',
    days: Math.floor(totalHours / 24),
    hours: totalHours % 24,
  }
}

export const formatPercent = (value: number, locale: Locale) =>
  new Intl.NumberFormat(locale, {
    style: 'percent',
    maximumFractionDigits: 0,
  }).format(value)

/** Seconds within a day → "06:20". */
export const formatClock = (seconds: number, locale: Locale) =>
  new Intl.DateTimeFormat(locale, {
    hour: '2-digit',
    minute: '2-digit',
    hourCycle: 'h23',
    timeZone: 'UTC',
  }).format(new Date(WEEK_START_MS + seconds * 1000))
