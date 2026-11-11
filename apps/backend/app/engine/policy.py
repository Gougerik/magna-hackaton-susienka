"""Safety stock, Min/Max, stacks and request time (mandatory calculations 3, 4, 6).

Formulas (D18): SS = z × σ_LT × d with σ_LT = ratio × LT, Min = d × LT + SS, Max = Min + Q,
Q = one AMR batch; Min and Max rounded up to full stacks. The point-of-use trigger uses the
same formula with the tier-2 delivery time instead of the AMR lead time.
"""

import math
from statistics import NormalDist

from app.domain.models import MaterialPolicy, ScenarioParams
from app.engine.lead_time import (
    amr_lead_time_s,
    consumption_during_lt,
    tier2_delivery_s,
)


def service_z(availability: float) -> float:
    """One-sided z-score for the required availability (99.5 % → 2.576)."""
    return NormalDist().inv_cdf(availability)


def safety_stock(
    demand_per_h: float, lead_time_s: float, params: ScenarioParams
) -> float:
    sigma_lt_h = params.sigma_lt_ratio * lead_time_s / 3600
    return service_z(params.availability) * sigma_lt_h * demand_per_h


def round_up_to_stacks(qty: float, pcs_per_stack: int) -> int:
    """Pieces rounded up to whole stacks; at least one stack for any positive quantity."""
    return math.ceil(qty / pcs_per_stack) * pcs_per_stack


def request_after_s(max_qty: float, min_qty: float, demand_per_h: float) -> float:
    """Seconds from a full refill (Max) until stock reaches Min and the AMR request is created."""
    if demand_per_h <= 0:
        return math.inf
    return (max_qty - min_qty) / demand_per_h * 3600


def line_trigger(
    demand_per_h: float, pcs_per_stack: int, params: ScenarioParams
) -> int:
    """Pieces left at the point of use when the next stack is requested from the Line-2 SM.

    Covers consumption during one tier-2 delivery (load + hop + unload) plus safety stock with
    the same z and σ ratio as Min (decisions.md assumption 22); at most the slot capacity.
    """
    if demand_per_h <= 0:
        return 0
    delivery = tier2_delivery_s(params)
    pieces = consumption_during_lt(demand_per_h, delivery) + safety_stock(
        demand_per_h, delivery, params
    )
    return min(math.ceil(pieces), params.line_slot_stacks * pcs_per_stack)


def material_policy(
    material: str,
    family: str,
    demand_per_h: float,
    pcs_per_stack: int,
    params: ScenarioParams,
) -> MaterialPolicy:
    """Stock policy for one material.

    `demand_per_h` is the average rate over the planned production time of the week
    (JPH × share of variants using the material), as in the golden values (MAG-20).
    A material with zero demand gets no stock and no stacks.
    """
    lead_time = amr_lead_time_s(params)
    lt_demand = consumption_during_lt(demand_per_h, lead_time)
    ss = safety_stock(demand_per_h, lead_time, params)
    if demand_per_h <= 0:
        min_qty = max_qty = stacks_full = stacks_empty = 0
    else:
        batch = params.amr_capacity_stacks * pcs_per_stack
        min_qty = round_up_to_stacks(lt_demand + ss, pcs_per_stack)
        max_qty = min_qty + batch
        stacks_full = max_qty // pcs_per_stack
        # empties go back one AMR batch at a time (decisions.md assumption 7)
        stacks_empty = params.amr_capacity_stacks
    return MaterialPolicy(
        id=material,
        family=family,
        demand_per_h=demand_per_h,
        lead_time_s=lead_time,
        lead_time_demand=lt_demand,
        safety_stock=ss,
        min=min_qty,
        max=max_qty,
        pcs_per_stack=pcs_per_stack,
        stacks_full=stacks_full,
        stacks_empty=stacks_empty,
        line_trigger=line_trigger(demand_per_h, pcs_per_stack, params),
    )
