import { useEffect, useState } from 'react'

import { cn } from '@magna/ui/lib/utils'
import { NavLink, Outlet, useSearchParams } from 'react-router'
import { useTranslations } from 'use-intl'

import { LanguageSwitcher } from '@/components/language-switcher'
import { dashboardDefaults } from '@/lib/dashboard-params'
import { SCENARIO_PARAM } from '@/lib/simulation'

export const NAV_ITEMS = [
  // Simulation pages share `?scenario=`; moving between them keeps it.
  { to: '/', key: 'dashboard', keepsScenario: false },
  { to: '/layout', key: 'layout', keepsScenario: false },
  { to: '/simulation', key: 'simulation', keepsScenario: true },
  { to: '/changeover', key: 'changeover', keepsScenario: true },
  { to: '/amr', key: 'amr', keepsScenario: true },
  { to: '/copilot', key: 'copilot', keepsScenario: false },
] as const

export const AppLayout = () => {
  const t = useTranslations()
  const [params, setParams] = useState(dashboardDefaults)
  const [values, setValues] = useState(dashboardDefaults)
  const [searchParams] = useSearchParams()
  const scenario = searchParams.get(SCENARIO_PARAM)
  const scenarioSearch = scenario
    ? `?${new URLSearchParams({ [SCENARIO_PARAM]: scenario })}`
    : ''

  useEffect(() => {
    const timeout = window.setTimeout(() => setParams(values), 300)

    return () => window.clearTimeout(timeout)
  }, [values])

  return (
    <div className="flex min-h-screen flex-col">
      <header className="border-b bg-card">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-x-6 gap-y-3 px-4 py-3">
          <h1 className="text-lg font-semibold">{t('app.title')}</h1>
          <nav
            aria-label={t('header.navLabel')}
            className="order-last -mx-1 flex w-full gap-1 overflow-x-auto md:order-none md:w-auto"
          >
            {NAV_ITEMS.map(({ to, key, keepsScenario }) => (
              <NavLink
                className={({ isActive }) =>
                  cn(
                    'rounded-md px-3 py-1.5 text-sm font-medium whitespace-nowrap text-muted-foreground transition-colors hover:bg-accent hover:text-foreground',
                    isActive &&
                      'bg-primary text-primary-foreground hover:bg-primary hover:text-primary-foreground',
                  )
                }
                end={to === '/'}
                key={to}
                to={{
                  pathname: to,
                  search: keepsScenario ? scenarioSearch : '',
                }}
              >
                {t(`nav.${key}`)}
              </NavLink>
            ))}
          </nav>
          <div className="ml-auto">
            <LanguageSwitcher />
          </div>
        </div>
      </header>
      <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-6">
        <Outlet context={{ params, setValues, values }} />
      </main>
    </div>
  )
}
