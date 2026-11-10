import { useState } from 'react'

import type { ToolCallRecord } from '@magna/queries'
import { Button } from '@magna/ui/components/button'
import { ChevronDownIcon, ChevronRightIcon } from 'lucide-react'
import { useTranslations } from 'use-intl'

import { formatDecimal, formatInteger } from '@/lib/formatters'
import { useCopilotLocale } from '@/lib/locale'

const MAX_NUMBERS = 6

// The UI shows numbers from the tool result, never from the model's text (D8).
const keyNumbers = (result: ToolCallRecord['result']) =>
  Object.entries(result)
    .filter(
      (entry): entry is [string, number] =>
        typeof entry[1] === 'number' && Number.isFinite(entry[1]),
    )
    .slice(0, MAX_NUMBERS)

export const ToolCallList = ({
  toolCalls,
}: {
  toolCalls: ToolCallRecord[]
}) => {
  const t = useTranslations('copilot')
  const { locale } = useCopilotLocale()
  const [open, setOpen] = useState(false)

  if (toolCalls.length === 0) return null

  return (
    <div className="mt-2">
      <Button
        aria-expanded={open}
        className="-ml-2 h-7 px-2 text-xs text-muted-foreground"
        onClick={() => setOpen((value) => !value)}
        size="sm"
        variant="ghost"
      >
        {open ? <ChevronDownIcon /> : <ChevronRightIcon />}
        {t('toolCalls', { count: toolCalls.length })}
      </Button>
      {open && (
        <ul className="mt-1 space-y-2">
          {toolCalls.map((call, index) => (
            <li
              className="rounded-md border bg-background p-2 text-xs"
              key={`${call.name}-${index}`}
            >
              <p className="font-mono font-medium">{call.name}</p>
              <dl className="mt-1 grid grid-cols-[auto_1fr] gap-x-3 gap-y-0.5">
                {keyNumbers(call.result).map(([key, value]) => (
                  <div className="contents" key={key}>
                    <dt className="font-mono text-muted-foreground">{key}</dt>
                    <dd className="tabular-nums">
                      {Number.isInteger(value)
                        ? formatInteger(value, locale)
                        : formatDecimal(value, locale)}
                    </dd>
                  </div>
                ))}
              </dl>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
