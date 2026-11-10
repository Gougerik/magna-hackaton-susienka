import type { AmrRequest } from '@magna/queries'
import { Badge } from '@magna/ui/components/badge'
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
import { isOpenAt } from '@/lib/simulation'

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

const formatSlack = (seconds: number) => {
  const total = Math.round(Math.abs(seconds))
  const minutes = String(Math.floor(total / 60)).padStart(2, '0')
  const remainder = String(total % 60).padStart(2, '0')

  return `${seconds < 0 ? '−' : ''}${minutes}:${remainder}`
}

export const AmrQueue = ({
  requests,
  atS,
}: {
  requests: AmrRequest[]
  atS?: number
}) => {
  const t = useTranslations('amrQueue')
  const { locale } = useCopilotLocale()
  const sorted = requests
    .filter((request) => atS === undefined || isOpenAt(request, atS))
    .sort((a, b) => a.priority - b.priority)

  return (
    <section aria-label={t('title')}>
      <h3 className="mb-2 text-lg font-semibold">{t('title')}</h3>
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
              const status = atS === undefined ? request.status : currentStatus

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
                  <TableCell>{formatSlack(request.slack_s)}</TableCell>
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
