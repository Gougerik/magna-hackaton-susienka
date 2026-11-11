import { useListScenarios } from '@magna/queries'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@magna/ui/components/select'
import { useTranslations } from 'use-intl'

import { useScenarioId } from '@/lib/simulation'

export const ScenarioSelect = ({
  value,
  onChange,
}: {
  value: string
  onChange: (id: string) => void
}) => {
  const { data: scenarios = [] } = useListScenarios()
  const t = useTranslations('scenarios')
  const selected = scenarios.find(({ id }) => id === value)

  return (
    <div className="space-y-2">
      <Select
        disabled={!scenarios.length}
        onValueChange={onChange}
        value={value}
      >
        <SelectTrigger aria-label={t('label')}>
          <SelectValue placeholder={t('label')} />
        </SelectTrigger>
        <SelectContent>
          {scenarios.map(({ id, name }) => (
            <SelectItem key={id} value={id}>
              {t.has(`${id}.name`) ? t(`${id}.name`) : name}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>
      {selected && (
        <p className="text-sm text-muted-foreground">
          {t.has(`${selected.id}.description`)
            ? t(`${selected.id}.description`)
            : selected.description}
        </p>
      )}
    </div>
  )
}

/** Scenario select bound to `?scenario=` – shared by the simulation, changeover and AMR pages. */
export const PageScenarioSelect = () => {
  const [scenarioId, setScenarioId] = useScenarioId()

  return (
    <div className="mb-4">
      <ScenarioSelect onChange={setScenarioId} value={scenarioId} />
    </div>
  )
}
