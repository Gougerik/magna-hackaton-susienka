import { useTranslations } from 'use-intl'

import { CopilotChat } from '@/components/copilot-chat'
import { PageHeader } from '@/components/page-header'

export const CopilotPage = () => {
  const t = useTranslations('pages.copilot')

  return (
    <>
      <PageHeader description={t('description')} title={t('title')} />
      <CopilotChat />
    </>
  )
}
