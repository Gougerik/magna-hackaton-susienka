import { ApiError } from '@magna/queries/custom-instance'
import { MutationCache, QueryCache, QueryClient } from '@tanstack/react-query'
import { toast } from 'sonner'
import { useTranslations } from 'use-intl'

const ApiErrorToast = ({ error }: { error: unknown }) => {
  const t = useTranslations('errors')

  return (
    <div>
      <p className="font-medium">{t('apiTitle')}</p>
      <p className="text-muted-foreground">
        {error instanceof ApiError
          ? t('apiStatus', { status: error.status })
          : t('apiNetwork')}
      </p>
    </div>
  )
}

// Rendered by <Toaster /> inside IntlProvider, so the message is translated.
const notifyApiError = (error: unknown) => {
  toast.error(<ApiErrorToast error={error} />)
}

export const createQueryClient = () =>
  new QueryClient({
    queryCache: new QueryCache({ onError: notifyApiError }),
    mutationCache: new MutationCache({
      // Mutations that render their own error state opt out with
      // `meta: { skipErrorToast: true }`.
      onError: (error, _variables, _context, mutation) => {
        if (mutation.meta?.skipErrorToast !== true) notifyApiError(error)
      },
    }),
    defaultOptions: {
      queries: {
        retry: 1,
        refetchOnWindowFocus: false,
      },
    },
  })
