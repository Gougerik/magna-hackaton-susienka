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
import { MaterialsPage } from '@/pages/materials-page'

const Kpis = ({ params }: { params: ListMaterialsParams }) => {
  const { data: materials = [] } = useListMaterials(params)
  const { data: supermarket } = useGetSupermarket(params)
  const { data: slots = [] } = useListLineSideSlots(params)
  const { locale } = useCopilotLocale()
  const t = useTranslations('dashboard')
  const full = materials.reduce(
    (sum, material) => sum + material.stacks_full,
    0,
  )
  const empty = materials.reduce(
    (sum, material) => sum + material.stacks_empty,
    0,
  )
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
    [t('lineSide'), formatInteger(slots.length, locale)],
    [
      t('critical'),
      formatInteger(
        materials.filter(
          (material) => material.lead_time_demand >= material.min,
        ).length,
        locale,
      ),
    ],
  ]

  return (
    <section
      aria-label={t('kpis')}
      className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5"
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
  const t = useTranslations('dashboard')
  const fields: Array<[keyof typeof dashboardDefaults, string, number]> = [
    ['jph', t('jph'), 1],
    ['availability', t('availability'), 0.001],
    ['sigma_lt_ratio', t('sigma'), 0.01],
    ['amr_speed_mps', t('speed'), 0.01],
    ['amr_load_s', t('handling'), 1],
    ['amr_distance_m', t('distance'), 1],
  ]

  return (
    <div className="space-y-6">
      <section
        aria-labelledby="parameters-heading"
        className="rounded border border-slate-200 p-4"
      >
        <div className="mb-3 flex items-center justify-between gap-4">
          <h2 className="text-xl font-semibold" id="parameters-heading">
            {t('title')}
          </h2>
          <Button
            onClick={() => setValues(dashboardDefaults)}
            type="button"
            variant="outline"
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
                onChange={(event) =>
                  setValues((current) => ({
                    ...current,
                    [key]: Number(event.target.value),
                  }))
                }
                step={step}
                type="number"
                value={values[key]}
              />
            </label>
          ))}
        </div>
      </section>
      <Kpis params={params} />
      <MaterialsPage params={params} />
    </div>
  )
}
