import { useState } from 'react'

import { IntlProvider, useTranslations } from 'use-intl'

import enMessages from '../../messages/en.json'
import skMessages from '../../messages/sk.json'

import { SupermarketLayout } from '@/components/supermarket-layout'
import { getStoredLocale, type Locale, storeLocale } from '@/lib/locale'
import { MaterialsPage } from '@/pages/materials-page'

const messages = {
  en: enMessages,
  sk: skMessages,
}

type LanguageSwitcherProps = {
  locale: Locale
  onLocaleChange: (locale: Locale) => void
}

const LanguageSwitcher = ({
  locale,
  onLocaleChange,
}: LanguageSwitcherProps) => {
  const t = useTranslations('header')

  return (
    <label className="text-sm font-medium" htmlFor="locale">
      {t('languageLabel')}
      <select
        className="ml-2 rounded border border-slate-300 bg-white px-2 py-1"
        id="locale"
        onChange={(event) => onLocaleChange(event.target.value as Locale)}
        value={locale}
      >
        <option value="sk">{t('languageSk')}</option>
        <option value="en">{t('languageEn')}</option>
      </select>
    </label>
  )
}

const AppContent = ({ locale, onLocaleChange }: LanguageSwitcherProps) => {
  const t = useTranslations('app')

  return (
    <main className="mx-auto flex min-h-screen max-w-2xl flex-col gap-6 p-8">
      <header className="flex items-center justify-between gap-4">
        <h1 className="text-2xl font-semibold">{t('title')}</h1>
        <LanguageSwitcher locale={locale} onLocaleChange={onLocaleChange} />
      </header>
      <MaterialsPage />
      <SupermarketLayout />
    </main>
  )
}

export const App = () => {
  const [locale, setLocale] = useState<Locale>(getStoredLocale)

  const handleLocaleChange = (nextLocale: Locale) => {
    setLocale(nextLocale)
    storeLocale(nextLocale)
  }

  return (
    <IntlProvider locale={locale} messages={messages[locale]}>
      <AppContent locale={locale} onLocaleChange={handleLocaleChange} />
    </IntlProvider>
  )
}

export default App
