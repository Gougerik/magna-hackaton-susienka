import { createContext, useContext } from 'react'

import type { Locale } from '@/lib/locale'

type LocaleSwitch = {
  locale: Locale
  setLocale: (locale: Locale) => void
}

export const LocaleSwitchContext = createContext<LocaleSwitch | null>(null)

export const useLocaleSwitch = (): LocaleSwitch => {
  const value = useContext(LocaleSwitchContext)

  if (!value) {
    throw new Error('useLocaleSwitch must be used inside LocaleSwitchContext')
  }

  return value
}
