import { ApiError } from '@magna/queries/custom-instance'
import { MutationCache, QueryCache, QueryClient } from '@tanstack/react-query'
import { toast } from 'sonner'
import { useTranslations } from 'use-intl'

const ApiErrorToast = ({
  error,
  showServerDetail,
}: {
  error: unknown
  showServerDetail?: boolean
}) => {
  const t = useTranslations('errors')
  const body = error instanceof ApiError ? error.body : undefined
  const detail =
    body && typeof body === 'object' && 'detail' in body ? body.detail : body
  const serverMessage = Array.isArray(detail)
    ? detail
        .flatMap((item) => (typeof item?.msg === 'string' ? [item.msg] : []))
        .join(' · ')
    : typeof detail === 'string' && detail

  return (
    <div>
      <p className="font-medium">{t('apiTitle')}</p>
      <p className="text-muted-foreground">
        {error instanceof ApiError
          ? t('apiStatus', { status: error.status })
          : t('apiNetwork')}
      </p>
      {showServerDetail && serverMessage && <p>{serverMessage}</p>}
    </div>
  )
}

// Rendered by <Toaster /> inside IntlProvider, so the message is translated.
const notifyApiError = (error: unknown) => {
  toast.error(<ApiErrorToast error={error} />)
}

export const createQueryClient = () =>
  new QueryClient({
    // Queries and mutations that render their own error state opt out with
    // `meta: { skipErrorToast: true }`.
    queryCache: new QueryCache({
      onError: (error, query) => {
        if (query.meta?.skipErrorToast === true) return
        notifyApiError(error)
      },
    }),
    mutationCache: new MutationCache({
      // `meta.showServerDetail` adds the API detail to the toast.
      onError: (error, _variables, _context, mutation) => {
        if (mutation.meta?.skipErrorToast === true) return
        toast.error(
          <ApiErrorToast
            error={error}
            showServerDetail={mutation.meta?.showServerDetail === true}
          />,
        )
      },
    }),
    defaultOptions: {
      queries: {
        retry: 1,
        refetchOnWindowFocus: false,
      },
    },
  })
