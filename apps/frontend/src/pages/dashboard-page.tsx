import { Card, CardContent } from '@magna/ui/components/card'
import { useTranslations } from 'use-intl'

import { PageHeader } from '@/components/page-header'
import { MaterialsPage } from '@/pages/materials-page'

export const DashboardPage = () => {
  const t = useTranslations('pages.dashboard')

  return (
    <>
      <PageHeader description={t('description')} title={t('title')} />
      <Card>
        <CardContent>
          <MaterialsPage />
        </CardContent>
      </Card>
    </>
  )
}
