import { Card, CardContent } from '@magna/ui/components/card'
import { useTranslations } from 'use-intl'

import { MaterialFlow } from '@/components/material-flow'
import { PageHeader } from '@/components/page-header'
import { SupermarketLayout } from '@/components/supermarket-layout'
import { useDashboardParams } from '@/lib/dashboard-params'

export const LayoutPage = () => {
  const { params } = useDashboardParams()
  const t = useTranslations('pages.layout')

  return (
    <>
      <PageHeader description={t('description')} title={t('title')} />
      <div className="space-y-4">
        <Card>
          <CardContent>
            <SupermarketLayout params={params} />
          </CardContent>
        </Card>
        <Card>
          <CardContent>
            <MaterialFlow params={params} />
          </CardContent>
        </Card>
      </div>
    </>
  )
}
