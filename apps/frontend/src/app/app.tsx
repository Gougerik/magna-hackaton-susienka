import { useMemo, useState } from 'react'

import { Toaster } from '@magna/ui/components/sonner'
import { TooltipProvider } from '@magna/ui/components/tooltip'
import { createBrowserRouter, RouterProvider } from 'react-router'
import { IntlProvider } from 'use-intl'

import enMessages from '../../messages/en.json'
import skMessages from '../../messages/sk.json'

import { routes } from '@/app/routes'
import { getStoredLocale, type Locale, storeLocale } from '@/lib/locale'
import { LocaleSwitchContext } from '@/lib/locale-context'

const messages = {
  en: enMessages,
  sk: skMessages,
}

type AppProps = {
  router?: ReturnType<typeof createBrowserRouter>
}

export const App = ({ router }: AppProps) => {
  const [locale, setLocale] = useState<Locale>(getStoredLocale)
  const [browserRouter] = useState(() => router ?? createBrowserRouter(routes))

  const localeSwitch = useMemo(
    () => ({
      locale,
      setLocale: (nextLocale: Locale) => {
        setLocale(nextLocale)
        storeLocale(nextLocale)
      },
    }),
    [locale],
  )

  return (
    <IntlProvider
      locale={locale}
      messages={messages[locale]}
      timeZone="Europe/Bratislava"
    >
      <LocaleSwitchContext value={localeSwitch}>
        <TooltipProvider>
          <RouterProvider router={browserRouter} />
          <Toaster closeButton position="bottom-right" />
        </TooltipProvider>
      </LocaleSwitchContext>
    </IntlProvider>
  )
}

export default App
