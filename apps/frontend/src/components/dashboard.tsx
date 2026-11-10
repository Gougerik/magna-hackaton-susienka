import { useEffect, useState } from 'react'

import {
  type ListMaterialsParams,
  useGetSupermarket,
  useListLineSideSlots,
  useListMaterials,
} from '@magna/queries'
import { useTranslations } from 'use-intl'

import { MaterialFlow } from './material-flow'
import { SupermarketLayout } from './supermarket-layout'

import { formatDecimal, formatInteger } from '@/lib/formatters'
import { useCopilotLocale } from '@/lib/locale'
import { MaterialsPage } from '@/pages/materials-page'

const defaults = {
  amr_distance_m: 200,
  amr_load_s: 30,
  amr_speed_mps: 1.11,
  availability: 0.995,
  jph: 55,
  sigma_lt_ratio: 0.25,
} satisfies ListMaterialsParams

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
        <div
          className="rounded border border-slate-200 bg-white p-3"
          key={label}
        >
          <p className="text-sm text-slate-600">{label}</p>
          <p className="text-lg font-semibold">{value}</p>
        </div>
      ))}
    </section>
  )
}

export const Dashboard = () => {
  const [values, setValues] = useState(defaults)
  const [params, setParams] = useState(defaults)
  const t = useTranslations('dashboard')
  const fields: Array<[keyof typeof defaults, string, number]> = [
    ['jph', t('jph'), 1],
    ['availability', t('availability'), 0.001],
    ['sigma_lt_ratio', t('sigma'), 0.01],
    ['amr_speed_mps', t('speed'), 0.01],
    ['amr_load_s', t('handling'), 1],
    ['amr_distance_m', t('distance'), 1],
  ]

  useEffect(() => {
    const timeout = window.setTimeout(() => setParams(values), 300)

    return () => window.clearTimeout(timeout)
  }, [values])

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
          <button
            className="rounded border border-slate-300 px-3 py-1 text-sm"
            onClick={() => setValues(defaults)}
            type="button"
          >
            {t('reset')}
          </button>
        </div>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {fields.map(([key, label, step]) => (
            <label
              className="flex flex-col gap-1 text-sm font-medium"
              key={key}
            >
              {label}
              <input
                className="rounded border border-slate-300 px-2 py-1"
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
      <SupermarketLayout params={params} />
      <MaterialFlow params={params} />
    </div>
  )
}
