import { Card, CardContent } from '@magna/ui/components/card'
import { useTranslations } from 'use-intl'

import { PageHeader } from '@/components/page-header'

type PlaceholderPageProps = {
  page: 'layout' | 'simulation' | 'changeover' | 'amr' | 'copilot'
}

// Route stub until the feature page lands (batch 1/2 issues).
export const PlaceholderPage = ({ page }: PlaceholderPageProps) => {
  const t = useTranslations('pages')

  return (
    <>
      <PageHeader
        description={t(`${page}.description`)}
        title={t(`${page}.title`)}
      />
      <Card>
        <CardContent className="text-muted-foreground">
          {t('placeholder')}
        </CardContent>
      </Card>
    </>
  )
}
