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
  full: 'var(--primary)',
  empty: 'var(--muted-foreground)',
  changeover: 'var(--chart-1)',
}

// Room above the first lane for its family labels (font 0.16 m).
const LABEL_MARGIN_M = 0.25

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
  // One label per family block (MAG-44 grid): above its top-left position.
  const familyLabels = useMemo(() => {
    const blocks = new Map<string, { x: number; y: number }>()

    for (const position of layout) {
      const family = materialById.get(position.material ?? '')?.family

      if (!family) continue

      const block = blocks.get(family)

      blocks.set(family, {
        x: Math.min(block?.x ?? Infinity, position.x),
        y: Math.min(block?.y ?? Infinity, position.y),
      })
    }

    return [...blocks].map(([family, { x, y }]) => ({ family, x, y: y - 0.05 }))
  }, [layout, materialById])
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
        className="h-auto w-full rounded border bg-muted"
        role="img"
        viewBox={`0 ${-LABEL_MARGIN_M} ${summary.width_m} ${summary.depth_m + LABEL_MARGIN_M}`}
      >
        <rect
          fill="var(--background)"
          height={summary.depth_m}
          stroke="var(--border)"
          width={summary.width_m}
          x="0"
          y="0"
        />
        {familyLabels.map((label) => (
          <text
            fill="var(--foreground)"
            fontSize="0.16"
            key={label.family}
            x={label.x}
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
            stroke="var(--background)"
            strokeWidth="0.02"
            width={position.width}
            x={position.x}
            y={position.y}
          >
            <title>{position.material ?? t('legend.changeover')}</title>
          </rect>
        ))}
      </svg>
      <div aria-live="polite" className="min-h-6 text-sm text-muted-foreground">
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
        <h3 className="text-lg font-semibold" id="layout-heading">
          {t('title')}
        </h3>
        <p className="text-sm text-muted-foreground">{t('description')}</p>
      </div>
      <dl className="grid grid-cols-2 gap-3 text-sm sm:grid-cols-4">
        <div>
          <dt className="text-muted-foreground">{t('positions')}</dt>
          <dd className="font-semibold">
            {formatInteger(summary.positions, locale)}
          </dd>
        </div>
        <div>
          <dt className="text-muted-foreground">{t('dimensions')}</dt>
          <dd className="font-semibold">
            {t('dimensionValue', {
              depth: formatDecimal(summary.depth_m, locale),
              width: formatDecimal(summary.width_m, locale),
            })}
          </dd>
        </div>
        <div>
          <dt className="text-muted-foreground">{t('area')}</dt>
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
