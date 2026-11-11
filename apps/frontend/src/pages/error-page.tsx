// Router error boundary: catches render/loader errors anywhere in the app.
import { useEffect } from 'react'

import { Button } from '@magna/ui/components/button'
import {
  Card,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from '@magna/ui/components/card'
import { Link, useRouteError } from 'react-router'
import { useTranslations } from 'use-intl'

export const ErrorPage = () => {
  const t = useTranslations()
  const error = useRouteError()

  useEffect(() => {
    console.error(error)
  }, [error])

  return (
    <div className="mx-auto flex min-h-screen max-w-lg items-center p-4">
      <Card className="w-full" role="alert">
        <CardHeader>
          <CardTitle>{t('errors.boundaryTitle')}</CardTitle>
          <CardDescription>{t('errors.boundaryDescription')}</CardDescription>
        </CardHeader>
        <CardFooter className="gap-2">
          <Button onClick={() => window.location.reload()}>
            {t('errors.reload')}
          </Button>
          <Button asChild variant="secondary">
            <Link reloadDocument to="/">
              {t('notFound.backHome')}
            </Link>
          </Button>
        </CardFooter>
      </Card>
    </div>
  )
}
