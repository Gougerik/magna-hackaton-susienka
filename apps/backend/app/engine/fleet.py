"""Minimum AMR fleet (D19). Pure functions, seconds and stacks.

Each trip carries up to `amr_capacity_stacks` full stacks to the Line-2 SM and takes the same
number of empty stacks back on the return leg, so empties need no extra trips.
"""

import math

from app.domain.models import MaterialPolicy, ScenarioParams
from app.engine.lead_time import amr_cycle_s


def stacks_per_h(policies: list[MaterialPolicy]) -> float:
    """Full stacks consumed per hour over all materials (= stacks to deliver)."""
    return sum(p.demand_per_h / p.pcs_per_stack for p in policies if p.demand_per_h > 0)


def amr_trips_per_h(policies: list[MaterialPolicy], params: ScenarioParams) -> float:
    return stacks_per_h(policies) / params.amr_capacity_stacks


def amr_utilisation(trips_per_h: float, fleet: int, params: ScenarioParams) -> float:
    """Share of time the fleet is busy driving and handling."""
    if fleet == 0:
        return 0.0
    return trips_per_h * amr_cycle_s(params) / 3600 / fleet


def amr_fleet(trips_per_h: float, params: ScenarioParams) -> int:
    """`ceil(trips/h × cycle / 3600 / utilisation)`; no demand needs no AMR."""
    if trips_per_h <= 0:
        return 0
    busy_h_per_h = trips_per_h * amr_cycle_s(params) / 3600
    return math.ceil(busy_h_per_h / params.amr_utilisation)
