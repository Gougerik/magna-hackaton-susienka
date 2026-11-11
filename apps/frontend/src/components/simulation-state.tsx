import type { ReactNode } from 'react'

import type { SimulationResult } from '@magna/queries'
import { Button } from '@magna/ui/components/button'
import { Card, CardContent } from '@magna/ui/components/card'
import { useTranslations } from 'use-intl'

import type { useSimulationRun } from '@/lib/simulation'

type SimulationStateProps = {
  run: ReturnType<typeof useSimulationRun>
  children: (result: SimulationResult) => ReactNode
}

/** Loading / error frame shared by the simulation and changeover pages. */
export const SimulationState = ({ run, children }: SimulationStateProps) => {
  const t = useTranslations('simulation')

  if (run.data) return children(run.data)

  return (
    <Card>
      <CardContent className="flex flex-wrap items-center gap-3 text-sm text-muted-foreground">
        {run.isError ? (
          <>
            <p role="alert">{t('error')}</p>
            <Button onClick={run.retry} type="button" variant="secondary">
              {t('retry')}
            </Button>
          </>
        ) : (
          <p role="status">{t('loading')}</p>
        )}
      </CardContent>
    </Card>
  )
}
