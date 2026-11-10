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


Slot = tuple[PositionKind, str | None]


def _block(slots: list[Slot]) -> list[tuple[int, int, Slot]]:
    """Two back-to-back rows, filled column by column: (column, row, slot)."""
    return [(index // 2, index % 2, slot) for index, slot in enumerate(slots)]


def _pack(widths: list[int], lane_cols: int) -> list[tuple[int, int]]:
    """Place blocks left to right, wrapping to a new lane at ``lane_cols``: (lane, col)."""
    placed: list[tuple[int, int]] = []
    lane = col = 0
    for width in widths:
        if col and col + width > lane_cols:
            lane, col = lane + 1, 0
        placed.append((lane, col))
        col += width
    return placed


def supermarket_layout(
    policies: list[MaterialPolicy],
    params: ScenarioParams,
    *,
    changeover_positions: int = 0,
    stacks_per_position: int = 1,
    aisle_m: float = 1.5,
) -> SupermarketSummary:
    """Compact grid: one two-row block per material family, AMR aisles between lanes.

    Each block holds the family's full and empty positions in two back-to-back rows,
    so every position faces an aisle. Blocks are packed into lanes; the lane length
    is chosen so the footprint is as close to square as possible (ties → smaller area).
    """
    if stacks_per_position < 1:
        raise ValueError("stacks_per_position must be positive")
    if changeover_positions < 0 or not math.isfinite(aisle_m) or aisle_m < 0:
        raise ValueError("changeover positions and aisle width must be non-negative")

    families: dict[str, list[Slot]] = {}
    for policy in policies:
        for kind, stacks in (
            ("full", policy.stacks_full),
            ("empty", policy.stacks_empty),
        ):
            positions = (stacks + stacks_per_position - 1) // stacks_per_position
            if positions:
                families.setdefault(policy.family, []).extend(
                    [(kind, policy.id)] * positions
                )
    blocks = [_block(slots) for slots in families.values()]
    if changeover_positions:
        blocks.append(_block([("changeover", None)] * changeover_positions))

    basket_w = params.basket_width_m
    basket_d = params.basket_depth_m
    lane_d = 2 * basket_d
    widths = [block[-1][0] + 1 for block in blocks]

    def footprint(lane_cols: int) -> tuple[float, float]:
        placed = _pack(widths, lane_cols)
        lanes = placed[-1][0] + 1
        cols = max(col + width for (_, col), width in zip(placed, widths, strict=True))
        return cols * basket_w, lanes * lane_d + (lanes - 1) * aisle_m

    def score(lane_cols: int) -> tuple[float, float]:
        width, depth = footprint(lane_cols)
        return abs(math.log(width / depth)), width * depth

    lane_cols = min(range(max(widths), sum(widths) + 1), key=score) if blocks else 0
    placed = _pack(widths, lane_cols)
    layout = [
        SupermarketPosition(
            x=(start + col) * basket_w,
            y=lane * (lane_d + aisle_m) + row * basket_d,
            width=basket_w,
            depth=basket_d,
            kind=kind,
            material=material,
        )
        for (lane, start), block in zip(placed, blocks, strict=True)
        for col, row, (kind, material) in block
    ]
    width, depth = footprint(lane_cols) if blocks else (0.0, 0.0)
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
