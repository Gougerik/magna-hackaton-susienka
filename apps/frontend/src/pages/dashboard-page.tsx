import { useTranslations } from 'use-intl'

import { Dashboard } from '@/components/dashboard'
import { PageHeader } from '@/components/page-header'

export const DashboardPage = () => {
  const t = useTranslations('pages.dashboard')

  return (
    <>
      <PageHeader description={t('description')} title={t('title')} />
      <Dashboard />
    </>
  )
}
