"""Whole calculation chain over one dataset: plan → demand → policies → supermarket, line side.

Pure functions; the API passes the loaded dataset and the request's ScenarioParams.
"""

import logging

from app.domain.models import (
    BomLine,
    LineSideSlot,
    Material,
    MaterialPolicy,
    PlanSlot,
    ScenarioParams,
    SimulationResult,
    SupermarketSummary,
)
from app.engine.consumption import average_demand_per_h, expand_plan
from app.engine.fleet import amr_fleet, amr_trips_per_h
from app.engine.layout import supermarket_layout
from app.engine.line_side import (
    changeover_zone_families,
    line_side_slots,
    variant_sequence,
)
from app.engine.policy import material_policy

logger = logging.getLogger(__name__)


def material_policies(
    plan: list[PlanSlot],
    bom: list[BomLine],
    materials: list[Material],
    params: ScenarioParams,
) -> list[MaterialPolicy]:
    """Policy for every material the plan consumes, in converter order."""
    demand = average_demand_per_h(plan, bom, params)
    stock = {m.id: m for m in materials}
    family = {line.material: line.family for line in bom}
    policies = []
    for material_id in dict.fromkeys(line.material for line in bom):
        if demand.get(material_id, 0) <= 0:
            continue
        if material_id not in stock:
            logger.warning("No stack capacity for %s – skipped", material_id)
            continue
        policies.append(
            material_policy(
                material_id,
                family[material_id],
                demand[material_id],
                stock[material_id].pcs_per_stack,
                params,
            )
        )
    return policies


def supermarket(
    plan: list[PlanSlot],
    bom: list[BomLine],
    materials: list[Material],
    params: ScenarioParams,
) -> SupermarketSummary:
    """Layout sized from the policies plus staging positions for the changeover zone."""
    zone = changeover_zone_families(plan, bom) * params.line_slot_stacks
    return supermarket_layout(
        material_policies(plan, bom, materials, params),
        params,
        changeover_positions=zone,
    )


def line_side(
    plan: list[PlanSlot], bom: list[BomLine], params: ScenarioParams
) -> list[LineSideSlot]:
    """Line side at the start of the plan: first variant running, second one prepared."""
    sequence = variant_sequence(plan)
    if not sequence:
        return []
    upcoming = sequence[1] if len(sequence) > 1 else None
    return line_side_slots(sequence[0], upcoming, plan, bom, params)


def simulation(
    plan: list[PlanSlot],
    bom: list[BomLine],
    materials: list[Material],
    params: ScenarioParams,
    *,
    low_stock_materials: list[str] | None = None,
    low_stock_ratio: float = 1.0,
) -> SimulationResult:
    """Week simulation with the minimum AMR fleet; some materials may start below Min."""
    from app.sim.simulation import simulate

    policies = material_policies(plan, bom, materials, params)
    fleet = max(1, amr_fleet(amr_trips_per_h(policies, params), params))
    low = {
        p.id: p.min * low_stock_ratio
        for p in policies
        if p.id in (low_stock_materials or [])
    }
    return simulate(
        expand_plan(plan, params), bom, policies, fleet, params, low_stock=low
    )
