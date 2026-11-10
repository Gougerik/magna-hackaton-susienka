"""Size and arrange the Line-2 supermarket using calculated stack counts."""

import math
from typing import Literal

from app.domain.models import (
    MaterialPolicy,
    ScenarioParams,
    SupermarketPosition,
    SupermarketSummary,
)
from app.engine.fleet import amr_fleet, amr_trips_per_h
from app.engine.lead_time import amr_cycle_s

PositionKind = Literal["full", "empty", "changeover"]


def supermarket_layout(
    policies: list[MaterialPolicy],
    params: ScenarioParams,
    *,
    changeover_positions: int = 0,
    stacks_per_position: int = 1,
    aisle_m: float = 1.5,
) -> SupermarketSummary:
    """Lay out one row per material, plus a row of reserved changeover floor positions."""
    if stacks_per_position < 1:
        raise ValueError("stacks_per_position must be positive")
    if changeover_positions < 0 or not math.isfinite(aisle_m) or aisle_m < 0:
        raise ValueError("changeover positions and aisle width must be non-negative")

    rows: list[list[tuple[PositionKind, str | None]]] = []
    for policy in policies:
        row: list[tuple[PositionKind, str | None]] = []
        for kind, stacks in (
            ("full", policy.stacks_full),
            ("empty", policy.stacks_empty),
        ):
            positions = (stacks + stacks_per_position - 1) // stacks_per_position
            row.extend([(kind, policy.id)] * positions)
        if row:
            rows.append(row)
    if changeover_positions:
        rows.append([("changeover", None)] * changeover_positions)

    basket_w = params.basket_width_m
    basket_d = params.basket_depth_m
    layout = [
        SupermarketPosition(
            x=col * basket_w,
            y=row_index * (basket_d + aisle_m),
            width=basket_w,
            depth=basket_d,
            kind=kind,
            material=material,
        )
        for row_index, row in enumerate(rows)
        for col, (kind, material) in enumerate(row)
    ]
    width = max(map(len, rows), default=0) * basket_w
    depth = len(rows) * basket_d + max(len(rows) - 1, 0) * aisle_m
    trips = amr_trips_per_h(policies, params)
    return SupermarketSummary(
        positions=len(layout),
        area_m2=width * depth,
        width_m=width,
        depth_m=depth,
        amr_fleet=amr_fleet(trips, params),
        amr_trips_per_h=trips,
        amr_cycle_s=amr_cycle_s(params),
        layout=layout,
    )
