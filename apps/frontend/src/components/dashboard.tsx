import { useState } from 'react'

import {
  type ListMaterialsParams,
  useGetSupermarket,
  useListLineSideSlots,
  useListMaterials,
} from '@magna/queries'
import { Button } from '@magna/ui/components/button'
import { Card, CardContent } from '@magna/ui/components/card'
import { Input } from '@magna/ui/components/input'
import { useTranslations } from 'use-intl'

import { dashboardDefaults, useDashboardParams } from '@/lib/dashboard-params'
import { formatDecimal, formatInteger } from '@/lib/formatters'
import { useCopilotLocale } from '@/lib/locale'
import { useFormatDuration, useSimulationQuery } from '@/lib/simulation'
import { MaterialsPage } from '@/pages/materials-page'

type Parameter = keyof typeof dashboardDefaults

const isValidParameter = (key: Parameter, value: number) => {
  if (!Number.isFinite(value) || value < 0) return false
  if (key === 'availability') return value > 0.5 && value < 1

  return value > 0 || key === 'amr_load_s' || key === 'sigma_lt_ratio'
}

// 4 km/h = 1.111… m/s – show a readable value; the state keeps full precision.
const displayValue = (value: number) => Number(value.toFixed(3))

const Kpis = ({ params }: { params: ListMaterialsParams }) => {
  const { data: materials = [] } = useListMaterials(params)
  const { data: supermarket } = useGetSupermarket(params)
  const { data: slots } = useListLineSideSlots(params)
  // Week simulation with the same parameters: materials that would risk a line stop.
  const { data: simulation } = useSimulationQuery(
    { params },
    { keepPrevious: true, skipErrorToast: true },
  )
  const { locale } = useCopilotLocale()
  const formatDuration = useFormatDuration()
  const t = useTranslations('dashboard')
  const atRisk = new Set(
    simulation?.requests
      .filter(
        ({ reason, slack_s }) => reason === 'replenishment' && slack_s < 0,
      )
      .map(({ material }) => material),
  ).size
  const full = materials.reduce(
    (sum, material) => sum + material.stacks_full,
    0,
  )
  const empty = materials.reduce(
    (sum, material) => sum + material.stacks_empty,
    0,
  )
  const familyCount = slots?.filter((slot) => slot.kind === 'family').length
  const changeover = slots?.find((slot) => slot.kind === 'changeover')
  const values = [
    [t('stacks'), t('stacksValue', { empty, full })],
    [
      t('area'),
      supermarket
        ? t('areaValue', { area: formatDecimal(supermarket.area_m2, locale) })
        : '—',
    ],
    [
      t('fleet'),
      supermarket ? formatInteger(supermarket.amr_fleet, locale) : '—',
    ],
    [
      t('lineSide'),
      familyCount === undefined ? '—' : formatInteger(familyCount, locale),
    ],
    [
      t('changeoverZone'),
      changeover ? t('changeoverCapacity', { stacks: changeover.stacks }) : '—',
    ],
    [
      t('critical'),
      simulation
        ? t('criticalValue', {
            count: atRisk,
            slack: formatDuration(simulation.kpis.min_slack_s),
          })
        : '—',
    ],
  ]

  return (
    <section
      aria-label={t('kpis')}
      className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6"
    >
      {values.map(([label, value]) => (
        <Card key={label} size="sm">
          <CardContent>
            <p className="text-sm text-muted-foreground">{label}</p>
            <p className="text-lg font-semibold">{value}</p>
          </CardContent>
        </Card>
      ))}
    </section>
  )
}

export const Dashboard = () => {
  const { params, setValues, values } = useDashboardParams()
  const [draft, setDraft] = useState<{ key: Parameter; value: string } | null>(
    null,
  )
  const t = useTranslations('dashboard')
  const fields: Array<[Parameter, string, number]> = [
    ['jph', t('jph'), 1],
    ['availability', t('availability'), 0.001],
    ['sigma_lt_ratio', t('sigma'), 0.01],
    ['amr_speed_mps', t('speed'), 0.01],
    ['amr_load_s', t('handling'), 1],
    ['amr_distance_m', t('distance'), 1],
  ]

  return (
    <div className="space-y-4">
      <Card aria-labelledby="parameters-heading" className="px-4" role="region">
        <div className="flex items-center justify-between gap-4">
          <h3 className="text-lg font-semibold" id="parameters-heading">
            {t('title')}
          </h3>
          <Button
            onClick={() => {
              setDraft(null)
              setValues(dashboardDefaults)
            }}
            type="button"
            variant="secondary"
          >
            {t('reset')}
          </Button>
        </div>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {fields.map(([key, label, step]) => (
            <label
              className="flex flex-col gap-1 text-sm font-medium"
              key={key}
            >
              {label}
              <Input
                min="0"
                onBlur={() => setDraft(null)}
                onChange={({ currentTarget }) => {
                  const { value, valueAsNumber } = currentTarget
                  setDraft({ key, value })
                  if (isValidParameter(key, valueAsNumber)) {
                    setValues((current) => ({
                      ...current,
                      [key]: valueAsNumber,
                      ...(key === 'amr_load_s' && {
                        amr_unload_s: valueAsNumber,
                      }),
                    }))
                  }
                }}
                step={step}
                type="number"
                value={
                  draft?.key === key ? draft.value : displayValue(values[key])
                }
              />
            </label>
          ))}
        </div>
      </Card>
      <Kpis params={params} />
      <MaterialsPage params={params} />
    </div>
  )
}
