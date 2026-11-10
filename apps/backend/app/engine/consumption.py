"""Production timeline and material consumption (mandatory calculation 1).

Time is seconds from Monday 00:00. Day shift starts at `day_shift_start_s` (06:00), night shift
follows it; each shift loses `break_s` in its middle. Within a day slots run in plan sequence
at `jph`; a different variant than the previous slot (also across days) first costs one
changeover. Production that does not fit the day's shifts spills into the next shift window.
"""

import math
from collections import defaultdict
from dataclasses import dataclass
from typing import Literal

from app.domain.models import BomLine, PlanSlot, ScenarioParams, Variant

DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
DAY_S = 24 * 3600
WEEK_S = 7 * DAY_S
_EPS = 1e-9


@dataclass(frozen=True)
class TimeSlot:
    start_s: float
    end_s: float
    kind: Literal["production", "changeover"]
    variant: Variant
    qty: float  # gearboxes built in this slot, 0 for changeover


def shift_windows(
    day: str, shift: str, params: ScenarioParams
) -> list[tuple[float, float]]:
    """Productive windows of one day for shift code `D`, `N` or `D+N` (break removed)."""
    day_start = DAYS.index(day) * DAY_S
    starts = {
        "D": [params.day_shift_start_s],
        "N": [params.day_shift_start_s + params.shift_s],
        "D+N": [params.day_shift_start_s, params.day_shift_start_s + params.shift_s],
    }[shift]
    windows = []
    for offset in starts:
        s = day_start + offset
        half = (params.shift_s - params.break_s) / 2
        windows += [(s, s + half), (s + half + params.break_s, s + params.shift_s)]
    return windows


def _run(
    windows: list[tuple[float, float]], cursor: float, duration: float
) -> tuple[list[tuple[float, float]], float]:
    """Consume `duration` seconds of productive time from `cursor` on."""
    segments, remaining = [], duration
    for ws, we in windows:
        if remaining <= _EPS:
            break
        if we <= cursor:
            continue
        s = max(ws, cursor)
        e = min(we, s + remaining)
        segments.append((s, e))
        remaining -= e - s
        cursor = e
    if remaining > _EPS:
        raise ValueError("Production plan exceeds the available shift time")
    return segments, cursor


def expand_plan(plan: list[PlanSlot], params: ScenarioParams) -> list[TimeSlot]:
    """Turn plan slots into a timeline of production and changeover slots."""
    by_day: dict[str, list[PlanSlot]] = defaultdict(list)
    for slot in plan:
        by_day[slot.day].append(slot)
    windows = sorted({w for s in plan for w in shift_windows(s.day, s.shift, params)})
    takt = 3600 / params.jph
    timeline: list[TimeSlot] = []
    cursor, previous = 0.0, None
    for day in DAYS:
        if day not in by_day:
            continue
        day_windows = [
            w for s in by_day[day] for w in shift_windows(day, s.shift, params)
        ]
        cursor = max(cursor, min(ws for ws, _ in day_windows))
        for slot in sorted(by_day[day], key=lambda s: s.seq):
            if previous is not None and slot.variant != previous:
                segments, cursor = _run(windows, cursor, params.changeover_s)
                timeline += [
                    TimeSlot(s, e, "changeover", slot.variant, 0) for s, e in segments
                ]
            segments, cursor = _run(windows, cursor, slot.qty * takt)
            timeline += [
                TimeSlot(s, e, "production", slot.variant, (e - s) / takt)
                for s, e in segments
            ]
            previous = slot.variant
    return timeline


def bom_by_type(bom: list[BomLine]) -> dict[str, list[tuple[str, int]]]:
    """Variant type → [(material, pieces per gearbox)]. The converter has no drive column."""
    index: dict[str, list[tuple[str, int]]] = defaultdict(list)
    for line in bom:
        index[line.variant.type].append((line.material, line.qty))
    return index


def unmapped_variants(plan: list[PlanSlot], bom: list[BomLine]) -> list[str]:
    """Planned variant types without converter rows (they consume nothing – report them)."""
    index = bom_by_type(bom)
    return sorted({s.variant.type for s in plan if s.variant.type not in index})


def consumption(
    slots: list[TimeSlot], bom: list[BomLine], bucket_s: float = 3600
) -> dict[str, list[float]]:
    """Pieces per material per time bucket (default hourly) over the week or longer."""
    index = bom_by_type(bom)
    horizon = max([WEEK_S] + [s.end_s for s in slots])
    buckets = math.ceil(horizon / bucket_s)
    result: dict[str, list[float]] = {}
    for slot in slots:
        if slot.kind != "production" or slot.end_s <= slot.start_s:
            continue
        rate = slot.qty / (slot.end_s - slot.start_s)  # gearboxes per second
        first, last = (
            int(slot.start_s // bucket_s),
            int((slot.end_s - _EPS) // bucket_s),
        )
        for b in range(first, last + 1):
            overlap = min(slot.end_s, (b + 1) * bucket_s) - max(
                slot.start_s, b * bucket_s
            )
            for material, qty in index.get(slot.variant.type, []):
                series = result.setdefault(material, [0.0] * buckets)
                series[b] += rate * overlap * qty
    return result


def per_day(series: list[float], bucket_s: float = 3600) -> list[float]:
    """Aggregate a bucketed series into days (Monday first)."""
    per = round(DAY_S / bucket_s)
    return [sum(series[i : i + per]) for i in range(0, len(series), per)]


def average_demand_per_h(
    plan: list[PlanSlot], bom: list[BomLine], params: ScenarioParams
) -> dict[str, float]:
    """Average rate while the line produces: JPH × share of gearboxes using the material.

    This is `d` for safety stock and Min/Max (decisions.md assumption 9, golden values MAG-20).
    """
    total = sum(s.qty for s in plan)
    if total == 0:
        return {}
    index = bom_by_type(bom)
    pieces: dict[str, float] = defaultdict(float)
    for slot in plan:
        for material, qty in index.get(slot.variant.type, []):
            pieces[material] += slot.qty * qty
    production_h = total / params.jph
    return {m: p / production_h for m, p in pieces.items()}
