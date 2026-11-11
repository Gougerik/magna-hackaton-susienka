import { Button } from '@magna/ui/components/button'
import { Link } from 'react-router'
import { useTranslations } from 'use-intl'

export const NotFoundPage = () => {
  const t = useTranslations('notFound')

  return (
    <div className="flex flex-col items-start gap-4">
      <h2 className="text-2xl font-semibold">{t('title')}</h2>
      <Button asChild variant="secondary">
        <Link to="/">{t('backHome')}</Link>
      </Button>
    </div>
  )
}
