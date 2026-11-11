import { useTranslations } from 'use-intl'

import { ChangeoverView } from '@/components/changeover-view'
import { PageHeader } from '@/components/page-header'
import { PageScenarioSelect } from '@/components/scenario-select'
import { SimulationState } from '@/components/simulation-state'
import { useSimulationRun } from '@/lib/simulation'

export const ChangeoverPage = () => {
  const t = useTranslations('pages.changeover')
  const run = useSimulationRun()

  return (
    <>
      <PageHeader description={t('description')} title={t('title')} />
      <PageScenarioSelect />
      <SimulationState run={run}>
        {(result) => <ChangeoverView key={run.scenarioId} result={result} />}
      </SimulationState>
    </>
  )
}
