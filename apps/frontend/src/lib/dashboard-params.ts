import type { Dispatch, SetStateAction } from 'react'

import type { ListMaterialsParams } from '@magna/queries'
import { useOutletContext } from 'react-router'

export const dashboardDefaults = {
  amr_distance_m: 200,
  amr_load_s: 30,
  amr_unload_s: 30,
  amr_speed_mps: 4 / 3.6,
  availability: 0.995,
  jph: 55,
  sigma_lt_ratio: 0.25,
} satisfies ListMaterialsParams

export const useDashboardParams = () =>
  useOutletContext<{
    params: typeof dashboardDefaults
    values: typeof dashboardDefaults
    setValues: Dispatch<SetStateAction<typeof dashboardDefaults>>
  }>()

/** Dashboard fields the user changed – sent to the simulation over the scenario params. */
export const changedParams = (params: typeof dashboardDefaults) =>
  Object.fromEntries(
    Object.entries(params).filter(
      ([key, value]) =>
        value !== dashboardDefaults[key as keyof typeof dashboardDefaults],
    ),
  ) as Partial<typeof dashboardDefaults>
