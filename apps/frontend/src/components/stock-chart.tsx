import { useMemo } from 'react'

import type { MaterialSeries } from '@magna/queries'
import {
  type ChartConfig,
  ChartContainer,
  ChartTooltip,
  ChartTooltipContent,
} from '@magna/ui/components/chart'
import {
  CartesianGrid,
  Line,
  LineChart,
  ReferenceLine,
  XAxis,
  YAxis,
} from 'recharts'
import { useTranslations } from 'use-intl'

import { DAY_S, formatWeekday, formatWeekTime } from '@/lib/formatters'
import { useCopilotLocale } from '@/lib/locale'

type StockChartProps = {
  series: MaterialSeries
  t_s: number[]
  horizonS: number
  currentS: number
}

/** Stock of one material over the week with its Min trigger and the scrubbed time. */
export const StockChart = ({
  series,
  t_s,
  horizonS,
  currentS,
}: StockChartProps) => {
  const t = useTranslations('simulation.chart')
  const { locale } = useCopilotLocale()
  const config = {
    stock: { label: t('stock'), color: 'var(--chart-3)' },
  } satisfies ChartConfig
  const data = useMemo(
    () => t_s.map((time, index) => ({ t: time, stock: series.stock[index] })),
    [series.stock, t_s],
  )
  const dayTicks = Array.from(
    { length: Math.ceil(horizonS / DAY_S) },
    (_, day) => day * DAY_S,
  )

  return (
    <ChartContainer
      aria-label={t('label', { material: series.material })}
      className="aspect-auto h-48 w-full"
      config={config}
      role="img"
    >
      <LineChart data={data} margin={{ left: 0, right: 12, top: 8 }}>
        <CartesianGrid vertical={false} />
        <XAxis
          dataKey="t"
          domain={[0, horizonS]}
          tickFormatter={(value: number) =>
            formatWeekday(Math.floor(value / DAY_S), locale)
          }
          ticks={dayTicks}
          type="number"
        />
        <YAxis width={40} />
        <ChartTooltip
          content={
            <ChartTooltipContent
              labelFormatter={(_, payload) =>
                formatWeekTime(Number(payload[0]?.payload?.t ?? 0), locale)
              }
            />
          }
        />
        <ReferenceLine
          label={{
            position: 'insideTopLeft',
            value: t('min', { min: series.min }),
          }}
          stroke="var(--destructive)"
          strokeDasharray="4 4"
          y={series.min}
        />
        <ReferenceLine stroke="var(--foreground)" x={currentS} />
        <Line
          dataKey="stock"
          dot={false}
          isAnimationActive={false}
          stroke="var(--color-stock)"
          strokeWidth={2}
          type="linear"
        />
      </LineChart>
    </ChartContainer>
  )
}
