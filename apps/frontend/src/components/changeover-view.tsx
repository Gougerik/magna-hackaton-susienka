import { useState } from 'react'

import type { SimulationResult } from '@magna/queries'
import { Button } from '@magna/ui/components/button'
import { Card, CardContent } from '@magna/ui/components/card'
import { useTranslations } from 'use-intl'

import { ChangeoverDetail } from '@/components/changeover-detail'
import { ChangeoverGantt } from '@/components/changeover-gantt'
import { formatWeekTime } from '@/lib/formatters'
import { useCopilotLocale } from '@/lib/locale'

export const ChangeoverView = ({ result }: { result: SimulationResult }) => {
  const t = useTranslations('changeover')
  const { locale } = useCopilotLocale()
  const [selectedId, setSelectedId] = useState(result.changeovers[0]?.id)
  const selected = result.changeovers.find(
    (changeover) => changeover.id === selectedId,
  )

  return (
    <div className="space-y-4">
      <Card>
        <CardContent className="space-y-4">
          <ChangeoverGantt
            onSelect={(changeover) => setSelectedId(changeover.id)}
            result={result}
            selectedId={selectedId}
          />
          {result.changeovers.length ? (
            <div className="flex flex-wrap gap-2">
              {result.changeovers.map((changeover) => (
                <Button
                  aria-pressed={changeover.id === selectedId}
                  key={changeover.id}
                  onClick={() => setSelectedId(changeover.id)}
                  size="sm"
                  type="button"
                  variant={changeover.id === selectedId ? 'default' : 'outline'}
                >
                  {t('chip', {
                    time: formatWeekTime(changeover.start_s, locale),
                    from: changeover.from_variant,
                    to: changeover.to_variant,
                  })}
                </Button>
              ))}
            </div>
          ) : (
            <p className="text-sm text-muted-foreground">{t('empty')}</p>
          )}
        </CardContent>
      </Card>
      {selected && <ChangeoverDetail changeover={selected} result={result} />}
    </div>
  )
}
