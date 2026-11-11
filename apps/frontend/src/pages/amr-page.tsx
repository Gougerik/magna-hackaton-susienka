import { useTranslations } from 'use-intl'

import { AmrQueue } from '@/components/amr-queue'
import { PageHeader } from '@/components/page-header'
import { PageScenarioSelect } from '@/components/scenario-select'
import { SimulationState } from '@/components/simulation-state'
import { useSimulationRun } from '@/lib/simulation'

export const AmrPage = () => {
  const t = useTranslations('pages.amr')
  const run = useSimulationRun()

  return (
    <>
      <PageHeader description={t('description')} title={t('title')} />
      <PageScenarioSelect />
      <SimulationState run={run}>
        {(result) => <AmrQueue requests={result.requests} />}
      </SimulationState>
    </>
  )
}
