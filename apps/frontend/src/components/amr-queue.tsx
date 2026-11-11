import { useState } from 'react'

import type { AmrRequest } from '@magna/queries'
import { Badge } from '@magna/ui/components/badge'
import { Button } from '@magna/ui/components/button'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@magna/ui/components/table'
import { useTranslations } from 'use-intl'

import { formatWeekTime } from '@/lib/formatters'
import { useCopilotLocale } from '@/lib/locale'
import { isOpenAt, useFormatDuration } from '@/lib/simulation'

const columns = [
  'material',
  'reason',
  'stacks',
  'created',
  'due',
  'slack',
  'priority',
  'status',
] as const

// Priority ranks requests open at the same moment; across the week the slack
// itself orders them (lowest first = closest to a line stop).
const bySlack = (a: AmrRequest, b: AmrRequest) =>
  a.slack_s - b.slack_s || a.created_s - b.created_s

export const AmrQueue = ({
  requests,
  atS,
}: {
  requests: AmrRequest[]
  atS?: number
}) => {
  const t = useTranslations('amrQueue')
  const { locale } = useCopilotLocale()
  const formatDuration = useFormatDuration()
  const [risksOnly, setRisksOnly] = useState(false)
  const week = atS === undefined
  const risks = requests.filter((request) => request.slack_s < 0).length
  const sorted = requests
    .filter((request) => atS === undefined || isOpenAt(request, atS))
    .filter((request) => !risksOnly || request.slack_s < 0)
    .sort(bySlack)

  return (
    <section aria-label={t('title')}>
      <h3 className="mb-2 text-lg font-semibold">{t('title')}</h3>
      {week && (
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <p className="text-sm text-muted-foreground">
            {t('summary', { total: requests.length, risks })}
          </p>
          <div className="flex gap-1">
            <Button
              aria-pressed={!risksOnly}
              onClick={() => setRisksOnly(false)}
              size="sm"
              variant={risksOnly ? 'outline' : 'default'}
            >
              {t('showAll')}
            </Button>
            <Button
              aria-pressed={risksOnly}
              onClick={() => setRisksOnly(true)}
              size="sm"
              variant={risksOnly ? 'default' : 'outline'}
            >
              {t('showRisks')}
            </Button>
          </div>
        </div>
      )}
      {sorted.length ? (
        <Table>
          <TableHeader>
            <TableRow>
              {columns.map((column) => (
                <TableHead key={column}>{t(column)}</TableHead>
              ))}
            </TableRow>
          </TableHeader>
          <TableBody>
            {sorted.map((request) => {
              const risk = request.slack_s < 0
              const inTransit =
                atS !== undefined && (request.dispatched_s ?? Infinity) <= atS
              const currentStatus = inTransit ? 'in_transit' : 'open'
              const status = week ? request.status : currentStatus

              return (
                <TableRow
                  className={
                    risk
                      ? 'bg-destructive/10 hover:bg-destructive/15'
                      : undefined
                  }
                  key={request.id}
                >
                  <TableCell>
                    {request.material}{' '}
                    {risk && <Badge variant="destructive">{t('risk')}</Badge>}
                  </TableCell>
                  <TableCell>{t(`reasons.${request.reason}`)}</TableCell>
                  <TableCell>{request.stacks}</TableCell>
                  <TableCell>
                    {formatWeekTime(request.created_s, locale)}
                  </TableCell>
                  <TableCell>{formatWeekTime(request.due_s, locale)}</TableCell>
                  <TableCell className="tabular-nums">
                    {formatDuration(request.slack_s)}
                  </TableCell>
                  <TableCell>{request.priority}</TableCell>
                  <TableCell>{t(`statuses.${status}`)}</TableCell>
                </TableRow>
              )
            })}
          </TableBody>
        </Table>
      ) : (
        <p className="text-sm text-muted-foreground">{t('empty')}</p>
      )}
    </section>
  )
}
