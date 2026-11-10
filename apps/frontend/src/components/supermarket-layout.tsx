import { useMemo, useState } from 'react'

import {
  type ListMaterialsParams,
  type MaterialPolicy,
  type SupermarketPosition,
  type SupermarketPositionKind,
  type SupermarketSummary,
  useGetSupermarket,
  useListMaterials,
} from '@magna/queries'
import { useTranslations } from 'use-intl'

import { formatDecimal, formatInteger } from '@/lib/formatters'
import { useCopilotLocale } from '@/lib/locale'

type SupermarketLayoutSvgProps = {
  layout: SupermarketPosition[]
  materials: MaterialPolicy[]
  summary: SupermarketSummary
}

const kindColor: Record<SupermarketPositionKind, string> = {
  full: 'hsl(var(--primary, 221 83% 53%))',
  empty: 'hsl(var(--muted-foreground, 100 8% 45%))',
  changeover: 'hsl(var(--accent, 38 92% 50%))',
}

const kindKeys: SupermarketPositionKind[] = ['full', 'empty', 'changeover']

export const SupermarketLayoutSvg = ({
  layout,
  materials,
  summary,
}: SupermarketLayoutSvgProps) => {
  const { locale } = useCopilotLocale()
  const t = useTranslations('layout')
  const [hovered, setHovered] = useState<SupermarketPosition | null>(null)
  const materialById = useMemo(
    () => new Map(materials.map((material) => [material.id, material])),
    [materials],
  )
  const familyLabels = useMemo(
    () =>
      layout
        .filter((position) => position.material)
        .filter(
          (position, index, positions) =>
            positions.findIndex(
              (candidate) => candidate.material === position.material,
            ) === index,
        )
        .map((position) => ({
          family: materialById.get(position.material ?? '')?.family,
          y: position.y + position.depth / 2,
        })),
    [layout, materialById],
  )
  const hoveredMaterial = hovered?.material
    ? materialById.get(hovered.material)
    : undefined

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap gap-4 text-sm" role="list">
        {kindKeys.map((kind) => (
          <div className="flex items-center gap-2" key={kind} role="listitem">
            <span
              aria-hidden="true"
              className="h-3 w-3 rounded-sm"
              style={{ backgroundColor: kindColor[kind] }}
            />
            <span>{t(`legend.${kind}`)}</span>
          </div>
        ))}
      </div>
      <svg
        aria-label={t('svgLabel')}
        className="h-auto w-full rounded border border-slate-200 bg-slate-50"
        role="img"
        viewBox={`-1 0 ${summary.width_m + 1} ${summary.depth_m}`}
      >
        <rect
          fill="white"
          height={summary.depth_m}
          stroke="hsl(var(--border, 214 32% 91%))"
          width={summary.width_m}
          x="0"
          y="0"
        />
        {familyLabels.map((label) => (
          <text
            fill="hsl(var(--foreground, 222 47% 11%))"
            fontSize="0.16"
            key={`${label.family}-${label.y}`}
            x="-0.95"
            y={label.y}
          >
            {label.family}
          </text>
        ))}
        {layout.map((position, index) => (
          <rect
            fill={kindColor[position.kind]}
            height={position.depth}
            key={`${position.x}-${position.y}-${position.kind}-${index}`}
            onMouseEnter={() => setHovered(position)}
            onMouseLeave={() => setHovered(null)}
            rx="0.03"
            stroke="white"
            strokeWidth="0.02"
            width={position.width}
            x={position.x}
            y={position.y}
          >
            <title>{position.material ?? t('legend.changeover')}</title>
          </rect>
        ))}
      </svg>
      <div aria-live="polite" className="min-h-6 text-sm text-slate-700">
        {hoveredMaterial
          ? t('hoverDetail', {
              material: hoveredMaterial.id,
              stacks: formatInteger(hoveredMaterial.stacks_full, locale),
              min: formatInteger(hoveredMaterial.min, locale),
              max: formatInteger(hoveredMaterial.max, locale),
            })
          : t('hoverHint')}
      </div>
    </div>
  )
}

export const SupermarketLayout = ({
  params,
}: {
  params?: ListMaterialsParams
}) => {
  const { data: summary, isPending, isError } = useGetSupermarket(params)
  const { data: materials = [] } = useListMaterials(params)
  const { locale } = useCopilotLocale()
  const t = useTranslations('layout')

  if (isPending) {
    return <p role="status">{t('loading')}</p>
  }

  if (isError || !summary) {
    return <p role="alert">{t('error')}</p>
  }

  return (
    <section aria-labelledby="layout-heading" className="space-y-4">
      <div>
        <h2 className="text-xl font-semibold" id="layout-heading">
          {t('title')}
        </h2>
        <p className="text-sm text-slate-600">{t('description')}</p>
      </div>
      <dl className="grid grid-cols-2 gap-3 text-sm sm:grid-cols-4">
        <div>
          <dt className="text-slate-600">{t('positions')}</dt>
          <dd className="font-semibold">
            {formatInteger(summary.positions, locale)}
          </dd>
        </div>
        <div>
          <dt className="text-slate-600">{t('dimensions')}</dt>
          <dd className="font-semibold">
            {t('dimensionValue', {
              depth: formatDecimal(summary.depth_m, locale),
              width: formatDecimal(summary.width_m, locale),
            })}
          </dd>
        </div>
        <div>
          <dt className="text-slate-600">{t('area')}</dt>
          <dd className="font-semibold">
            {t('areaValue', { area: formatDecimal(summary.area_m2, locale) })}
          </dd>
        </div>
      </dl>
      <SupermarketLayoutSvg
        layout={summary.layout}
        materials={materials}
        summary={summary}
      />
    </section>
  )
}
