import { useId } from 'react'

import {
  type LineSideSlot,
  type ListMaterialsParams,
  useListLineSideSlots,
  useListMaterials,
} from '@magna/queries'
import { useFormatter, useTranslations } from 'use-intl'

type FlowParams = ListMaterialsParams & { amr_distance_m: number }

// MAG-28 will add these fields to the generated client.
type FlowSlot = LineSideSlot & {
  variant?: string | null
  next_variant?: string | null
}

const SLOT_SPACING = 76
const LINE_HEIGHT = 16

/** Splits a label at the space nearest its middle so it fits a 140 px box. */
const twoLines = (text: string) => {
  const spaces = [...text.matchAll(/ /g)].map((match) => match.index)
  if (!spaces.length) return [text]
  const cut = spaces.reduce((best, index) =>
    Math.abs(index - text.length / 2) < Math.abs(best - text.length / 2)
      ? index
      : best,
  )

  return [text.slice(0, cut), text.slice(cut + 1)]
}

const Label = ({ text, x, y }: { text: string; x: number; y: number }) => {
  const lines = twoLines(text)

  return (
    <text x={x} y={y - ((lines.length - 1) * LINE_HEIGHT) / 2}>
      {lines.map((line, index) => (
        <tspan dy={index ? LINE_HEIGHT : 0} key={line} x={x}>
          {/* trailing space keeps the label one sentence for screen readers */}
          {index < lines.length - 1 ? `${line} ` : line}
        </tspan>
      ))}
    </text>
  )
}

export const MaterialFlow = ({ params }: { params: FlowParams }) => {
  const slots = useListLineSideSlots(params)
  const materials = useListMaterials(params)
  const t = useTranslations('flow')
  const format = useFormatter()
  const id = useId()
  const arrow = `url(#${id}-arrow)`

  if (slots.isError || materials.isError) {
    return <p role="alert">{t('error')}</p>
  }

  if (!slots.data || !materials.data) {
    return <p role="status">{t('loading')}</p>
  }

  const lineSideSlots: FlowSlot[] = slots.data
  const policies = new Map(materials.data.map((policy) => [policy.id, policy]))
  const height = Math.max(164, 68 + lineSideSlots.length * SLOT_SPACING)

  return (
    <section aria-labelledby={`${id}-heading`} className="space-y-2">
      <h3 className="text-lg font-semibold" id={`${id}-heading`}>
        {t('title')}
      </h3>
      <p className="text-sm text-muted-foreground">{t('description')}</p>
      <div className="overflow-x-auto rounded-lg border">
        <svg
          aria-label={t('title')}
          className="h-auto w-full min-w-[720px] text-foreground"
          role="img"
          viewBox={`0 0 760 ${height}`}
        >
          <defs>
            <marker
              id={`${id}-arrow`}
              markerHeight="8"
              markerWidth="8"
              orient="auto"
              refX="8"
              refY="4"
            >
              <path d="M0 0 L8 4 L0 8 Z" fill="currentColor" />
            </marker>
          </defs>
          <g fill="none" stroke="currentColor">
            <rect height="96" rx="6" width="140" x="16" y="52" />
            <rect height={height - 68} rx="6" width="140" x="306" y="52" />
            <line markerEnd={arrow} x1="156" x2="306" y1="84" y2="84" />
            <line
              markerEnd={arrow}
              strokeDasharray="5 4"
              x1="306"
              x2="156"
              y1="120"
              y2="120"
            />
          </g>
          <g fill="currentColor" fontSize="13" textAnchor="middle">
            <Label text={t('existing')} x={86} y={104} />
            <Label text={t('lineSupermarket')} x={376} y={104} />
            <text x="232" y="76">
              {t('route', {
                distance: format.number(params.amr_distance_m),
              })}
            </text>
            <Label text={t('return')} x={231} y={146} />
            <text x="665" y="35">
              {t('pointsOfUse')}
            </text>
          </g>
          {lineSideSlots.map((slot, index) => {
            const y = 52 + index * SLOT_SPACING
            const policy = slot.material
              ? policies.get(slot.material)
              : undefined
            const fallbackRate = slot.material ? t('unknown') : format.number(0)
            const rate =
              policy && policy.pcs_per_stack > 0
                ? format.number(policy.demand_per_h / policy.pcs_per_stack, {
                    maximumFractionDigits: 2,
                  })
                : fallbackRate
            const changeover = slot.kind === 'changeover'

            return (
              <g key={slot.id}>
                <rect
                  fill="none"
                  height="68"
                  rx="4"
                  stroke="currentColor"
                  width="158"
                  x="586"
                  y={y}
                />
                {!changeover && (
                  <>
                    <line
                      markerEnd={arrow}
                      stroke="currentColor"
                      x1="446"
                      x2="586"
                      y1={y + 28}
                      y2={y + 28}
                    />
                    <text
                      fill="currentColor"
                      fontSize="11"
                      textAnchor="middle"
                      x="516"
                      y={y + 20}
                    >
                      {t('shortHop', {
                        distance: format.number(slot.distance_m),
                        rate,
                      })}
                    </text>
                  </>
                )}
                <text fill="currentColor" fontSize="12" x="594" y={y + 17}>
                  {changeover ? t('changeover') : (slot.family ?? slot.id)}
                </text>
                <text fill="currentColor" fontSize="11" x="594" y={y + 34}>
                  {changeover
                    ? t('capacity', { stacks: slot.stacks })
                    : (slot.material ?? t('unassigned'))}
                </text>
                {!changeover && slot.variant && (
                  <text fill="currentColor" fontSize="11" x="594" y={y + 48}>
                    {t('activeVariant', { variant: slot.variant })}
                  </text>
                )}
                {slot.next_variant && (
                  <text fill="currentColor" fontSize="11" x="594" y={y + 61}>
                    {t('nextVariant', { variant: slot.next_variant })}
                  </text>
                )}
              </g>
            )
          })}
        </svg>
      </div>
    </section>
  )
}
