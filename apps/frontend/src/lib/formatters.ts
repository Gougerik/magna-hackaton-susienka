import type { Locale } from '@/lib/locale'

const numberFormatter = (locale: Locale, maximumFractionDigits: number) =>
  new Intl.NumberFormat(locale, {
    maximumFractionDigits,
    minimumFractionDigits: maximumFractionDigits,
  })

export const formatDecimal = (value: number, locale: Locale) =>
  numberFormatter(locale, 2).format(value)

export const formatInteger = (value: number, locale: Locale) =>
  numberFormatter(locale, 0).format(value)
