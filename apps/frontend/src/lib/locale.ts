import { useLocale } from 'use-intl'

export const DEFAULT_LOCALE = 'sk'

export const LOCALES = ['sk', 'en'] as const

export const LOCALE_STORAGE_KEY = 'magna-locale'

export type Locale = (typeof LOCALES)[number]

const isLocale = (value: string | null): value is Locale =>
  value !== null && LOCALES.includes(value as Locale)

export const getStoredLocale = (): Locale => {
  try {
    const locale = window.localStorage.getItem(LOCALE_STORAGE_KEY)

    return isLocale(locale) ? locale : DEFAULT_LOCALE
  } catch {
    return DEFAULT_LOCALE
  }
}

export const storeLocale = (locale: Locale) => {
  try {
    window.localStorage.setItem(LOCALE_STORAGE_KEY, locale)
  } catch {
    // Locale persistence is optional when browser storage is unavailable.
  }
}

export const useCopilotLocale = (): { locale: Locale } => ({
  locale: useLocale() as Locale,
})
