import type { ReactNode } from 'react'

import type { ChangeoverWindow, SimulationResult } from '@magna/queries'
import { Badge } from '@magna/ui/components/badge'
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from '@magna/ui/components/card'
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

import { formatWeekTime } from '@/lib/formatters'
import { useCopilotLocale } from '@/lib/locale'
import {
  changeoverRequests,
  lastDelivery,
  useFormatDuration,
  useLocationName,
} from '@/lib/simulation'

const Phase = ({ title, children }: { title: string; children: ReactNode }) => (
  <section className="space-y-2 rounded-md border p-3">
    <h4 className="text-sm font-semibold">{title}</h4>
    <dl className="space-y-1.5 text-sm">{children}</dl>
  </section>
)

const Fact = ({
  label,
  value,
  alert = false,
}: {
  label: string
  value: ReactNode
  alert?: boolean
}) => (
  <div>
    <dt className="text-xs text-muted-foreground">{label}</dt>
    <dd className={cn('font-medium', alert && 'text-destructive')}>{value}</dd>
  </div>
)

type ChangeoverDetailProps = {
  result: SimulationResult
  changeover: ChangeoverWindow
}

/** Before / during / after a changeover window and its AMR requests. */
export const ChangeoverDetail = ({
  result,
  changeover,
}: ChangeoverDetailProps) => {
  const t = useTranslations('changeover.detail')
  const { locale } = useCopilotLocale()
  const formatDuration = useFormatDuration()
  const locationName = useLocationName()
  const time = (seconds: number) => formatWeekTime(seconds, locale)
  const requests = changeoverRequests(result, changeover)
  const deliveries = requests.filter(
    (request) => request.reason === 'changeover',
  )
  const returns = requests.filter(
    (request) => request.reason === 'empty_return',
  )
  const delivered = lastDelivery(deliveries)
  const removed = lastDelivery(returns)

  return (
    <Card>
      <CardHeader>
        <CardTitle>
          {t('title', {
            id: changeover.id,
            from: changeover.from_variant,
            to: changeover.to_variant,
          })}
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="grid gap-3 md:grid-cols-3">
          <Phase title={t('before')}>
            <Fact
              label={t('prepStart')}
              value={t('prepStartValue', {
                time: time(changeover.prep_start_s),
                lead: formatDuration(
                  changeover.start_s - changeover.prep_start_s,
                ),
              })}
            />
            <Fact
              alert={delivered === null || delivered > changeover.start_s}
              label={t('newDelivered')}
              value={
                delivered === null
                  ? t('notYet', { count: deliveries.length })
                  : t('deliveredValue', {
                      time: time(delivered),
                      count: deliveries.length,
                    })
              }
            />
          </Phase>
          <Phase title={t('during')}>
            <Fact
              label={t('window')}
              value={t('windowValue', {
                start: time(changeover.start_s),
                end: time(changeover.end_s),
                duration: formatDuration(changeover.end_s - changeover.start_s),
              })}
            />
            <Fact
              label={t('families')}
              value={
                <span className="flex flex-wrap gap-1">
                  {changeover.changed_families.map((family) => (
                    <Badge key={family} variant="secondary">
                      {family}
                    </Badge>
                  ))}
                </span>
              }
            />
            <Fact
              label={t('reserve')}
              value={
                typeof result.params.changeover_reserve_s === 'number'
                  ? formatDuration(result.params.changeover_reserve_s)
                  : '—'
              }
            />
          </Phase>
          <Phase title={t('after')}>
            <Fact
              label={t('oldRemoved')}
              value={
                removed === null
                  ? t('notYet', { count: returns.length })
                  : t('deliveredValue', {
                      time: time(removed),
                      count: returns.length,
                    })
              }
            />
            <Fact label={t('running')} value={changeover.to_variant} />
          </Phase>
        </div>
        <div>
          <h4 className="mb-2 text-sm font-semibold">
            {t('requests', { count: requests.length })}
          </h4>
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>{t('columns.id')}</TableHead>
                <TableHead>{t('columns.reason')}</TableHead>
                <TableHead>{t('columns.material')}</TableHead>
                <TableHead>{t('columns.route')}</TableHead>
                <TableHead>{t('columns.created')}</TableHead>
                <TableHead>{t('columns.due')}</TableHead>
                <TableHead>{t('columns.delivered')}</TableHead>
                <TableHead className="text-right">
                  {t('columns.slack')}
                </TableHead>
                <TableHead>{t('columns.status')}</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {requests.map((request) => (
                <TableRow key={request.id}>
                  <TableCell className="font-mono text-xs">
                    {request.id}
                  </TableCell>
                  <TableCell>{t(`reasons.${request.reason}`)}</TableCell>
                  <TableCell>{request.material}</TableCell>
                  <TableCell>
                    {t('route', {
                      from: locationName(request.source),
                      to: locationName(request.destination),
                    })}
                  </TableCell>
                  <TableCell>{time(request.created_s)}</TableCell>
                  <TableCell>{time(request.due_s)}</TableCell>
                  <TableCell>
                    {typeof request.delivered_s === 'number'
                      ? time(request.delivered_s)
                      : '—'}
                  </TableCell>
                  <TableCell
                    className={cn(
                      'text-right tabular-nums',
                      request.slack_s < 0 && 'text-destructive',
                    )}
                  >
                    {formatDuration(request.slack_s)}
                  </TableCell>
                  <TableCell>{t(`statuses.${request.status}`)}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
      </CardContent>
    </Card>
  )
}
