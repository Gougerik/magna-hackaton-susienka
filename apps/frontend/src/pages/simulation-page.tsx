import { useTranslations } from 'use-intl'

import { PageHeader } from '@/components/page-header'
import { SimulationState } from '@/components/simulation-state'
import { SimulationView } from '@/components/simulation-view'
import { useSimulationRun } from '@/lib/simulation'

export const SimulationPage = () => {
  const t = useTranslations('pages.simulation')
  const run = useSimulationRun()

  return (
    <>
      {/* Slot: scenario select (Táňa) – sets `?scenario=` read by useSimulationRun. */}
      <PageHeader description={t('description')} title={t('title')} />
      <SimulationState run={run}>
        {(result) => (
          // Remount on a new result so the slider and selection start fresh.
          <SimulationView key={run.scenarioId} result={result} />
        )}
      </SimulationState>
    </>
  )
}
