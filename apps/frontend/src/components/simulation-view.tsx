import { useEffect, useState } from 'react'

import type { SimulationResult } from '@magna/queries'
import { Badge } from '@magna/ui/components/badge'
import { Button } from '@magna/ui/components/button'
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from '@magna/ui/components/card'
import { Slider } from '@magna/ui/components/slider'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@magna/ui/components/table'
import { cn } from '@magna/ui/lib/utils'
import { useTranslations } from 'use-intl'

import { AmrQueue } from '@/components/amr-queue'
import { StockChart } from '@/components/stock-chart'
import { formatInteger, formatPercent, formatWeekTime } from '@/lib/formatters'
import { useCopilotLocale } from '@/lib/locale'
import {
  eventsInSample,
  kpisAt,
  materialsAt,
  mostCriticalMaterials,
  useFormatDuration,
} from '@/lib/simulation'

const PLAY_STEP_MS = 300

const Kpis = ({
  result,
  index,
}: {
  result: SimulationResult
  index: number
}) => {
  const t = useTranslations('simulation.kpis')
  const { locale } = useCopilotLocale()
  const formatDuration = useFormatDuration()
  const atT = kpisAt(result, result.t_s[index] ?? 0)
  const week = result.kpis
  const cards = [
    {
      label: t('stockouts'),
      value: formatInteger(atT.stockouts, locale),
      week: t('stockoutsWeek', {
        count: week.stockouts,
        duration: formatDuration(week.stockout_s),
      }),
      alert: atT.stockouts > 0,
    },
    {
      label: t('minSlack'),
      value: atT.minSlackS === null ? '—' : formatDuration(atT.minSlackS),
      week: t('minSlackWeek', { duration: formatDuration(week.min_slack_s) }),
      alert: atT.minSlackS !== null && atT.minSlackS < 0,
    },
    {
      label: t('openRequests'),
      value: formatInteger(atT.openRequests, locale),
      week: t('openRequestsWeek', { max: week.max_open_requests }),
      alert: false,
    },
    {
      label: t('utilisation'),
      value: formatPercent(week.amr_utilisation, locale),
      week: t('utilisationAt', { busy: atT.inTransit, fleet: week.amr_fleet }),
      alert: false,
    },
  ]

  return (
    <section
      aria-label={t('label')}
      className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4"
    >
      {cards.map((card) => (
        <Card key={card.label} size="sm">
          <CardContent>
            <p className="text-sm text-muted-foreground">{card.label}</p>
            <p
              className={cn(
                'text-lg font-semibold',
                card.alert && 'text-destructive',
              )}
            >
              {card.value}
            </p>
            <p className="text-xs text-muted-foreground">{card.week}</p>
          </CardContent>
        </Card>
      ))}
    </section>
  )
}

const Events = ({
  result,
  index,
}: {
  result: SimulationResult
  index: number
}) => {
  const t = useTranslations('simulation.events')
  const { locale } = useCopilotLocale()
  const events = eventsInSample(result, index)

  return (
    <Card>
      <CardHeader>
        <CardTitle>{t('title')}</CardTitle>
      </CardHeader>
      <CardContent>
        {events.length ? (
          <ul className="space-y-2 text-sm">
            {events.map((event, position) => (
              <li
                className="flex flex-wrap items-center gap-2"
                key={`${event.t_s}-${event.kind}-${position}`}
              >
                <span className="font-mono text-xs text-muted-foreground">
                  {formatWeekTime(event.t_s, locale)}
                </span>
                <Badge
                  variant={
                    event.kind === 'stockout' ? 'destructive' : 'secondary'
                  }
                >
                  {t(`kinds.${event.kind}`)}
                </Badge>
                <span>{event.material ?? event.variant ?? event.message}</span>
              </li>
            ))}
          </ul>
        ) : (
          <p className="text-sm text-muted-foreground">{t('empty')}</p>
        )}
      </CardContent>
    </Card>
  )
}

const MaterialsAt = ({
  result,
  index,
  selected,
  onToggle,
}: {
  result: SimulationResult
  index: number
  selected: string[]
  onToggle: (material: string) => void
}) => {
  const t = useTranslations('simulation.materials')
  const { locale } = useCopilotLocale()
  const formatDuration = useFormatDuration()

  return (
    <Card>
      <CardHeader>
        <CardTitle>{t('title')}</CardTitle>
        <p className="text-sm text-muted-foreground">{t('hint')}</p>
      </CardHeader>
      <CardContent>
        <Table aria-label={t('title')}>
          <TableHeader>
            <TableRow>
              <TableHead>{t('chart')}</TableHead>
              <TableHead>{t('material')}</TableHead>
              <TableHead className="text-right">{t('stock')}</TableHead>
              <TableHead className="text-right">{t('min')}</TableHead>
              <TableHead className="text-right">
                {t('timeToStockout')}
              </TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {materialsAt(result, index).map((row) => (
              <TableRow key={row.material}>
                <TableCell>
                  <input
                    aria-label={t('toggle', { material: row.material })}
                    checked={selected.includes(row.material)}
                    className="size-4 accent-primary"
                    onChange={() => onToggle(row.material)}
                    type="checkbox"
                  />
                </TableCell>
                <TableCell className="font-medium">{row.material}</TableCell>
                <TableCell
                  className={cn(
                    'text-right tabular-nums',
                    row.belowMin && 'text-destructive',
                  )}
                >
                  {formatInteger(row.stock, locale)}
                </TableCell>
                <TableCell className="text-right tabular-nums">
                  {formatInteger(row.min, locale)}
                </TableCell>
                <TableCell className="text-right tabular-nums">
                  {row.beyondHorizon
                    ? t('beyondWeek')
                    : formatDuration(row.timeToStockoutS)}
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </CardContent>
    </Card>
  )
}

export const SimulationView = ({ result }: { result: SimulationResult }) => {
  const t = useTranslations('simulation')
  const { locale } = useCopilotLocale()
  const [index, setIndex] = useState(0)
  const [playing, setPlaying] = useState(false)
  const [selected, setSelected] = useState(() => mostCriticalMaterials(result))
  const lastIndex = Math.max(result.t_s.length - 1, 0)
  const currentS = result.t_s[index] ?? 0

  useEffect(() => {
    if (!playing) return undefined

    const timer = window.setInterval(
      () => setIndex((current) => Math.min(current + 1, lastIndex)),
      PLAY_STEP_MS,
    )

    return () => window.clearInterval(timer)
  }, [lastIndex, playing])

  // Stop at the end of the week.
  useEffect(() => {
    if (playing && index >= lastIndex) setPlaying(false)
  }, [index, lastIndex, playing])

  const toggle = (material: string) =>
    setSelected((current) =>
      current.includes(material)
        ? current.filter((item) => item !== material)
        : [...current, material],
    )

  return (
    <div className="space-y-4">
      <Card>
        <CardContent className="space-y-3">
          <div className="flex flex-wrap items-center gap-3">
            <Button
              onClick={() => {
                if (!playing && index >= lastIndex) setIndex(0)
                setPlaying(!playing)
              }}
              type="button"
              variant="secondary"
            >
              {playing ? t('pause') : t('play')}
            </Button>
            <p className="text-sm">
              <span className="text-muted-foreground">{t('time')}</span>{' '}
              <span className="font-semibold" data-testid="simulation-time">
                {formatWeekTime(currentS, locale, 'long')}
              </span>
            </p>
          </div>
          <Slider
            max={lastIndex}
            min={0}
            onValueChange={([value]) => {
              setPlaying(false)
              setIndex(value ?? 0)
            }}
            step={1}
            value={[index]}
          />
        </CardContent>
      </Card>
      <Kpis index={index} result={result} />
      <div className="grid gap-4 lg:grid-cols-2">
        {result.series
          .filter((series) => selected.includes(series.material))
          .map((series) => (
            <Card key={series.material} size="sm">
              <CardHeader>
                <CardTitle>{series.material}</CardTitle>
              </CardHeader>
              <CardContent>
                <StockChart
                  currentS={currentS}
                  horizonS={result.horizon_s}
                  series={series}
                  t_s={result.t_s}
                />
              </CardContent>
            </Card>
          ))}
      </div>
      <AmrQueue atS={currentS} requests={result.requests} />
      <div className="grid gap-4 lg:grid-cols-[2fr_1fr]">
        <MaterialsAt
          index={index}
          onToggle={toggle}
          result={result}
          selected={selected}
        />
        <Events index={index} result={result} />
      </div>
    </div>
  )
}
