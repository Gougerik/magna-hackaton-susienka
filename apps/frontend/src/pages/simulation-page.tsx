import { useTranslations } from 'use-intl'

import { PageHeader } from '@/components/page-header'
import { PageScenarioSelect } from '@/components/scenario-select'
import { SimulationState } from '@/components/simulation-state'
import { SimulationView } from '@/components/simulation-view'
import { useSimulationRun } from '@/lib/simulation'

export const SimulationPage = () => {
  const t = useTranslations('pages.simulation')
  const run = useSimulationRun()

  return (
    <>
      <PageHeader description={t('description')} title={t('title')} />
      <PageScenarioSelect />
      <SimulationState run={run}>
        {(result) => (
          // Remount on a new result so the slider and selection start fresh.
          <SimulationView key={run.scenarioId} result={result} />
        )}
      </SimulationState>
    </>
  )
}
