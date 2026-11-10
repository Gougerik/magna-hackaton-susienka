import { useTranslations } from 'use-intl'

import type { Locale } from '@/lib/locale'
import { useLocaleSwitch } from '@/lib/locale-context'

export const LanguageSwitcher = () => {
  const t = useTranslations('header')
  const { locale, setLocale } = useLocaleSwitch()

  return (
    <label className="text-sm font-medium" htmlFor="locale">
      {t('languageLabel')}
      <select
        className="ml-2 rounded-md border border-input bg-background px-2 py-1"
        id="locale"
        onChange={(event) => setLocale(event.target.value as Locale)}
        value={locale}
      >
        <option value="sk">{t('languageSk')}</option>
        <option value="en">{t('languageEn')}</option>
      </select>
    </label>
  )
}
