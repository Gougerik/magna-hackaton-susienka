import { useMemo, useState } from 'react'

import {
  type ListMaterialsParams,
  type MaterialPolicy,
  useListMaterials,
} from '@magna/queries'
import { useTranslations } from 'use-intl'

import { formatDecimal, formatInteger } from '@/lib/formatters'
import { useCopilotLocale } from '@/lib/locale'

const ALL_FAMILIES = 'all'

type SortKey = keyof MaterialPolicy

type Column = {
  id: SortKey
  format: (value: string | number) => string
  label: string
  tooltip: string
}

const compareMaterials = (
  left: MaterialPolicy,
  right: MaterialPolicy,
  key: SortKey,
) => {
  const leftValue = left[key]
  const rightValue = right[key]

  if (typeof leftValue === 'number' && typeof rightValue === 'number') {
    return leftValue - rightValue
  }

  return String(leftValue).localeCompare(String(rightValue))
}

export const MaterialsPage = ({ params }: { params?: ListMaterialsParams }) => {
  const { data: materials = [], isPending, isError } = useListMaterials(params)
  const { locale } = useCopilotLocale()
  const t = useTranslations('materials')
  const [family, setFamily] = useState(ALL_FAMILIES)
  const [sortKey, setSortKey] = useState<SortKey>('id')
  const [sortDirection, setSortDirection] = useState<
    'ascending' | 'descending'
  >('ascending')

  const columns: Column[] = [
    {
      id: 'id',
      format: String,
      label: t('columns.material'),
      tooltip: t('formulas.material'),
    },
    {
      id: 'family',
      format: String,
      label: t('columns.family'),
      tooltip: t('formulas.family'),
    },
    {
      id: 'demand_per_h',
      format: (value) => formatDecimal(Number(value), locale),
      label: t('columns.demandPerHour'),
      tooltip: t('formulas.demandPerHour'),
    },
    {
      id: 'lead_time_s',
      format: (value) => formatInteger(Number(value), locale),
      label: t('columns.leadTime'),
      tooltip: t('formulas.leadTime'),
    },
    {
      id: 'lead_time_demand',
      format: (value) => formatDecimal(Number(value), locale),
      label: t('columns.leadTimeDemand'),
      tooltip: t('formulas.leadTimeDemand'),
    },
    {
      id: 'safety_stock',
      format: (value) => formatDecimal(Number(value), locale),
      label: t('columns.safetyStock'),
      tooltip: t('formulas.safetyStock'),
    },
    {
      id: 'min',
      format: (value) => formatInteger(Number(value), locale),
      label: t('columns.min'),
      tooltip: t('formulas.min'),
    },
    {
      id: 'max',
      format: (value) => formatInteger(Number(value), locale),
      label: t('columns.max'),
      tooltip: t('formulas.max'),
    },
    {
      id: 'pcs_per_stack',
      format: (value) => formatInteger(Number(value), locale),
      label: t('columns.piecesPerStack'),
      tooltip: t('formulas.piecesPerStack'),
    },
    {
      id: 'stacks_full',
      format: (value) => formatInteger(Number(value), locale),
      label: t('columns.fullStacks'),
      tooltip: t('formulas.fullStacks'),
    },
    {
      id: 'stacks_empty',
      format: (value) => formatInteger(Number(value), locale),
      label: t('columns.emptyStacks'),
      tooltip: t('formulas.emptyStacks'),
    },
  ]

  const families = useMemo(
    () => [...new Set(materials.map((material) => material.family))].sort(),
    [materials],
  )

  const visibleMaterials = useMemo(() => {
    const filtered =
      family === ALL_FAMILIES
        ? materials
        : materials.filter((material) => material.family === family)
    const direction = sortDirection === 'ascending' ? 1 : -1

    return [...filtered].sort(
      (left, right) => direction * compareMaterials(left, right, sortKey),
    )
  }, [family, materials, sortDirection, sortKey])

  const selectSort = (nextKey: SortKey) => {
    if (nextKey === sortKey) {
      setSortDirection((direction) =>
        direction === 'ascending' ? 'descending' : 'ascending',
      )

      return
    }

    setSortKey(nextKey)
    setSortDirection('ascending')
  }

  if (isPending) {
    return <p role="status">{t('loading')}</p>
  }

  if (isError) {
    return <p role="alert">{t('error')}</p>
  }

  return (
    <section aria-labelledby="materials-heading" className="space-y-4">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h2 className="text-xl font-semibold" id="materials-heading">
            {t('title')}
          </h2>
          <p className="text-sm text-slate-600">{t('description')}</p>
        </div>
        <label
          className="flex flex-col gap-1 text-sm font-medium"
          htmlFor="family-filter"
        >
          {t('filterLabel')}
          <select
            className="rounded border border-slate-300 bg-white px-2 py-1"
            id="family-filter"
            onChange={(event) => setFamily(event.target.value)}
            value={family}
          >
            <option value={ALL_FAMILIES}>{t('allFamilies')}</option>
            {families.map((familyName) => (
              <option key={familyName} value={familyName}>
                {familyName}
              </option>
            ))}
          </select>
        </label>
      </div>
      <div className="overflow-x-auto rounded border border-slate-200">
        <table className="min-w-full border-collapse text-left text-sm">
          <thead className="bg-slate-50 text-slate-700">
            <tr>
              {columns.map((column) => (
                <th
                  aria-sort={sortKey === column.id ? sortDirection : 'none'}
                  className="border-b border-slate-200 p-3 font-semibold"
                  key={column.id}
                  scope="col"
                >
                  <button
                    className="cursor-pointer text-left underline decoration-dotted underline-offset-4"
                    onClick={() => selectSort(column.id)}
                    title={column.tooltip}
                    type="button"
                  >
                    {column.label}
                  </button>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {visibleMaterials.map((material) => (
              <tr className="odd:bg-white even:bg-slate-50" key={material.id}>
                {columns.map((column) => (
                  <td className="border-b border-slate-100 p-3" key={column.id}>
                    {column.format(material[column.id])}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  )
}
