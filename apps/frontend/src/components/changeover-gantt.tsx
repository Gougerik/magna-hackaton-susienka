import type { KeyboardEvent } from 'react'

import type { ChangeoverWindow, SimulationResult } from '@magna/queries'
import { useTranslations } from 'use-intl'

import {
  DAY_S,
  formatClock,
  formatWeekday,
  formatWeekTime,
} from '@/lib/formatters'
import { useCopilotLocale } from '@/lib/locale'
import { splitByDay } from '@/lib/simulation'

const WIDTH = 1000
const LABEL_W = 48
const PAD_RIGHT = 8
const HEADER_H = 20
const ROW_H = 36
const BAR_H = 22
// Changeovers last 20 min (~2 px of a day) – keep them visible and clickable.
const MIN_WINDOW_W = 5
const HOUR_TICKS = [0, 6, 12, 18, 24]
// chart-1 is too light for white labels.
const VARIANT_FILLS = [
  'var(--chart-2)',
  'var(--chart-3)',
  'var(--chart-4)',
  'var(--chart-5)',
]

const tickAnchor = (hour: number) => {
  if (hour === 0) return 'start'

  return hour === 24 ? 'end' : 'middle'
}

const x = (secondsInDay: number) =>
  LABEL_W + (secondsInDay / DAY_S) * (WIDTH - LABEL_W - PAD_RIGHT)

const rowY = (day: number) => HEADER_H + day * ROW_H + (ROW_H - BAR_H) / 2

type ChangeoverGanttProps = {
  result: SimulationResult
  selectedId: string | undefined
  onSelect: (changeover: ChangeoverWindow) => void
}

/** Week Gantt: one row per day, production slots per variant, changeover windows. */
export const ChangeoverGantt = ({
  result,
  selectedId,
  onSelect,
}: ChangeoverGanttProps) => {
  const t = useTranslations('changeover.gantt')
  const { locale } = useCopilotLocale()
  const days = Math.ceil(result.horizon_s / DAY_S)
  const height = HEADER_H + days * ROW_H
  const variants = [
    ...new Set(
      result.timeline
        .filter((slot) => slot.kind === 'production')
        .map((slot) => slot.variant),
    ),
  ]
  const fill = (variant: string) =>
    VARIANT_FILLS[variants.indexOf(variant) % VARIANT_FILLS.length]

  const onKey = (
    event: KeyboardEvent<SVGGElement>,
    changeover: ChangeoverWindow,
  ) => {
    if (event.key === 'Enter' || event.key === ' ') {
      event.preventDefault()
      onSelect(changeover)
    }
  }

  return (
    <div className="space-y-2">
      <div className="overflow-x-auto">
        <svg
          aria-label={t('label')}
          className="h-auto w-full min-w-[640px]"
          role="group"
          viewBox={`0 0 ${WIDTH} ${height}`}
        >
          {HOUR_TICKS.map((hour) => (
            <g key={hour}>
              <line
                stroke="var(--border)"
                x1={x(hour * 3600)}
                x2={x(hour * 3600)}
                y1={HEADER_H - 4}
                y2={height}
              />
              <text
                className="fill-muted-foreground text-[11px]"
                textAnchor={tickAnchor(hour)}
                x={x(hour * 3600)}
                y={12}
              >
                {formatClock((hour % 24) * 3600, locale)}
              </text>
            </g>
          ))}
          {Array.from({ length: days }, (_, day) => (
            <text
              className="fill-foreground text-[12px] font-medium"
              dominantBaseline="middle"
              key={day}
              x={0}
              y={rowY(day) + BAR_H / 2}
            >
              {formatWeekday(day, locale)}
            </text>
          ))}
          {result.timeline
            .filter((slot) => slot.kind === 'production')
            .flatMap((slot) =>
              splitByDay(slot.start_s, slot.end_s).map((segment) => {
                const width = x(segment.to_s) - x(segment.from_s)

                return (
                  <g key={`${slot.start_s}-${segment.day}`}>
                    <title>
                      {t('slot', {
                        variant: slot.variant,
                        qty: Math.round(slot.qty),
                        start: formatWeekTime(slot.start_s, locale),
                        end: formatWeekTime(slot.end_s, locale),
                      })}
                    </title>
                    <rect
                      fill={fill(slot.variant)}
                      height={BAR_H}
                      rx={3}
                      width={width}
                      x={x(segment.from_s)}
                      y={rowY(segment.day)}
                    />
                    {width > 44 && (
                      <text
                        className="pointer-events-none fill-white text-[11px]"
                        dominantBaseline="middle"
                        x={x(segment.from_s) + 4}
                        y={rowY(segment.day) + BAR_H / 2}
                      >
                        {slot.variant}
                      </text>
                    )}
                  </g>
                )
              }),
            )}
          {result.changeovers.map((changeover) => {
            const selected = changeover.id === selectedId
            const label = t('window', {
              from: changeover.from_variant,
              to: changeover.to_variant,
              time: formatWeekTime(changeover.start_s, locale),
            })

            return (
              <g
                aria-label={label}
                aria-pressed={selected}
                className="cursor-pointer outline-none [&:focus-visible>rect]:stroke-ring"
                key={changeover.id}
                onClick={() => onSelect(changeover)}
                onKeyDown={(event) => onKey(event, changeover)}
                role="button"
                tabIndex={0}
              >
                <title>{label}</title>
                {splitByDay(changeover.prep_start_s, changeover.start_s).map(
                  (segment) => (
                    <rect
                      fill="var(--primary)"
                      fillOpacity={0.3}
                      height={BAR_H}
                      key={`prep-${segment.day}`}
                      width={Math.max(x(segment.to_s) - x(segment.from_s), 1)}
                      x={x(segment.from_s)}
                      y={rowY(segment.day)}
                    />
                  ),
                )}
                {splitByDay(changeover.start_s, changeover.end_s).map(
                  (segment) => (
                    <rect
                      fill="var(--primary)"
                      height={BAR_H + 6}
                      key={`window-${segment.day}`}
                      rx={2}
                      stroke={selected ? 'var(--foreground)' : 'none'}
                      strokeWidth={2}
                      width={Math.max(
                        x(segment.to_s) - x(segment.from_s),
                        MIN_WINDOW_W,
                      )}
                      x={x(segment.from_s)}
                      y={rowY(segment.day) - 3}
                    />
                  ),
                )}
              </g>
            )
          })}
        </svg>
      </div>
      <ul className="flex flex-wrap gap-4 text-xs text-muted-foreground">
        <li className="flex items-center gap-1.5">
          <span className="inline-block size-3 rounded-sm bg-chart-3" />
          {t('legendProduction')}
        </li>
        <li className="flex items-center gap-1.5">
          <span className="inline-block size-3 rounded-sm bg-primary" />
          {t('legendChangeover')}
        </li>
        <li className="flex items-center gap-1.5">
          <span className="inline-block size-3 rounded-sm bg-primary/30" />
          {t('legendPrep')}
        </li>
      </ul>
    </div>
  )
}
