import { useSearchParams } from 'react-router'
import { useTranslations } from 'use-intl'

import { PageHeader } from '@/components/page-header'
import { ScenarioSelect } from '@/components/scenario-select'
import { SimulationState } from '@/components/simulation-state'
import { SimulationView } from '@/components/simulation-view'
import { useSimulationRun } from '@/lib/simulation'

export const SimulationPage = () => {
  const t = useTranslations('pages.simulation')
  const run = useSimulationRun()
  const [, setSearchParams] = useSearchParams()

  return (
    <>
      <PageHeader description={t('description')} title={t('title')} />
      <div className="mb-4">
        <ScenarioSelect
          onChange={(id) =>
            setSearchParams((current) => {
              const next = new URLSearchParams(current)
              next.set('scenario', id)

              return next
            })
          }
          value={run.scenarioId}
        />
      </div>
      <SimulationState run={run}>
        {(result) => (
          // Remount on a new result so the slider and selection start fresh.
          <SimulationView key={run.scenarioId} result={result} />
        )}
      </SimulationState>
    </>
  )
}
