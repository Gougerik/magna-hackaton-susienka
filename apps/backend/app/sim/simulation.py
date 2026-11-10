"""Fixed-step week simulation of the Line-2 supermarket (D4, mandatory calculation 6).

Every `STEP_S` the line consumes material along the production timeline. When the stock
position of a material (stock + pieces already requested) falls to Min, an AMR request for one
batch is created. A free AMR takes the open request with the lowest slack (`next_request`),
delivers after load + drive + unload (+ delay) and is free again after the full loop – it brings empties back on the return
leg, so empties need no own trip. Stock never goes below zero: a material at zero while the
line needs it counts as stock-out time (line stop for that material).
"""

import math
from bisect import bisect_right
from collections.abc import Callable
from dataclasses import dataclass, field
from itertools import accumulate

from app.domain.models import (
    AmrRequest,
    BomLine,
    ChangeoverWindow,
    MaterialPolicy,
    MaterialSeries,
    ScenarioParams,
    SimEvent,
    SimKpis,
    SimulationResult,
    TimelineSlot,
)
from app.engine.consumption import WEEK_S, TimeSlot, consumption
from app.engine.lead_time import amr_cycle_s, amr_lead_time_s, amr_travel_s
from app.engine.line_side import changed_families

STEP_S = 60.0
SAMPLE_S = 900.0
SOURCE, DESTINATION = "Existing SM", "Line-2 SM"


@dataclass
class _Material:
    policy: MaterialPolicy
    used: list[float]  # pieces consumed in each step
    cum: list[float]  # cum[i] = pieces consumed before step i
    stock: float
    on_order: float = 0.0
    stocked_out: bool = False
    samples: list[float] = field(default_factory=list)
    ttso: list[float] = field(default_factory=list)


def time_to_stockout_s(m: _Material, step: int, horizon_s: float) -> float:
    """Seconds until the planned consumption from `step` on exceeds the current stock."""
    end = bisect_right(m.cum, m.cum[step] + m.stock)
    if end >= len(m.cum):
        return horizon_s - step * STEP_S
    return (end - 1 - step) * STEP_S


def delivery_s(params: ScenarioParams) -> float:
    """Dispatch → material at the Line-2 SM: load, drive, unload, plus the scenario delay."""
    return (
        params.amr_load_s
        + amr_travel_s(params)
        + params.amr_unload_s
        + params.amr_delay_s
    )


def next_request(
    queue: list[AmrRequest], slack_now: Callable[[AmrRequest], float]
) -> AmrRequest:
    """Dispatch rule (mandatory calculation 9): lowest current slack first, then oldest.

    slack = time to stock-out − lead time; below zero the line stops unless this request is
    served now. Changeover and replenishment requests compete in the same queue.
    """
    return min(queue, key=lambda r: (slack_now(r), r.created_s))


def changeover_windows(
    slots: list[TimeSlot], bom: list[BomLine], params: ScenarioParams
) -> list[ChangeoverWindow]:
    """One window per variant change; changeover segments split by a break are merged."""
    windows: list[ChangeoverWindow] = []
    previous = ""
    for slot in slots:
        if slot.kind == "production":
            previous = slot.variant.type
        elif windows and windows[-1].end_s == slot.start_s:
            windows[-1].end_s = slot.end_s
        else:
            windows.append(
                ChangeoverWindow(
                    id=f"CO-{len(windows) + 1:02d}",
                    from_variant=previous,
                    to_variant=slot.variant.type,
                    prep_start_s=max(
                        0.0,
                        slot.start_s
                        - amr_lead_time_s(params)
                        - params.changeover_reserve_s,
                    ),
                    start_s=slot.start_s,
                    end_s=slot.end_s,
                    changed_families=changed_families(previous, slot.variant.type, bom),
                    request_ids=[],
                )
            )
    return windows


def simulate(
    slots: list[TimeSlot],
    bom: list[BomLine],
    policies: list[MaterialPolicy],
    fleet: int,
    params: ScenarioParams,
    *,
    low_stock: dict[str, float] | None = None,
) -> SimulationResult:
    """Simulate the timeline with `fleet` AMRs, every material starting at Max.

    `low_stock` (below-trigger scenario): when the line first needs that material, its stock
    is found to be only the given number of pieces – the request must be created at once.
    """
    horizon_s = max([float(WEEK_S)] + [s.end_s for s in slots])
    steps = math.ceil(horizon_s / STEP_S)
    horizon_s = steps * STEP_S
    per_step = consumption(slots, bom, STEP_S)
    lead_time = amr_lead_time_s(params)
    cycle, to_line = amr_cycle_s(params), delivery_s(params)
    sample_every = round(SAMPLE_S / STEP_S)

    materials: dict[str, _Material] = {}
    for p in policies:
        used = (per_step.get(p.id, []) + [0.0] * steps)[:steps]
        materials[p.id] = _Material(
            policy=p,
            used=used,
            cum=[0.0, *accumulate(used)],
            stock=float(p.max),
        )

    requests: list[AmrRequest] = []
    queue: list[AmrRequest] = []  # open, waiting for an AMR
    in_transit: list[AmrRequest] = []
    amr_free_at = [0.0] * max(fleet, 1)
    events: list[SimEvent] = []
    stockouts, stockout_s, max_open, busy_s = 0, 0.0, 0, 0.0

    for step in range(steps + 1):
        t = step * STEP_S

        def slack_now(r: AmrRequest, step: int = step) -> float:
            m = materials[r.material]
            return time_to_stockout_s(m, min(step, steps - 1), horizon_s) - lead_time

        for mid, pieces in (low_stock or {}).items():
            m = materials.get(mid)
            if m and step < steps and m.used[step] > 0 and m.cum[step] == 0:
                m.stock = pieces
        for r in [r for r in in_transit if r.delivered_s <= t]:
            m = materials[r.material]
            batch = r.stacks * m.policy.pcs_per_stack
            m.stock += batch
            m.on_order -= batch
            r.status = "delivered"
            in_transit.remove(r)
            events.append(
                SimEvent(t_s=t, kind="delivery", material=r.material, message=f"{r.id}")
            )

        for m in materials.values():
            p = m.policy
            if m.stock + m.on_order <= p.min and p.demand_per_h > 0:
                ttso = time_to_stockout_s(m, min(step, steps - 1), horizon_s)
                r = AmrRequest(
                    id=f"REQ-{len(requests) + 1:04d}",
                    material=p.id,
                    source=SOURCE,
                    destination=DESTINATION,
                    stacks=params.amr_capacity_stacks,
                    reason="replenishment",
                    created_s=t,
                    due_s=t + ttso,
                    slack_s=ttso - lead_time,
                    priority=1,
                    status="open",
                )
                m.on_order += r.stacks * p.pcs_per_stack
                requests.append(r)
                queue.append(r)
                events.append(
                    SimEvent(
                        t_s=t,
                        kind="request_created",
                        material=p.id,
                        message=f"{r.id} slack {r.slack_s:.0f} s",
                    )
                )

        # priority = rank in the open queue when the request is raised (1 = most urgent)
        ranked = sorted(queue, key=lambda r: (slack_now(r), r.created_s))
        for rank, r in enumerate(ranked, start=1):
            if r.created_s == t:
                r.priority = rank
        for i, free_at in enumerate(amr_free_at):
            if not queue or free_at > t:
                continue
            r = next_request(queue, slack_now)
            queue.remove(r)
            r.status, r.dispatched_s, r.delivered_s = "in_transit", t, t + to_line
            amr_free_at[i] = t + cycle
            busy_s += cycle
            in_transit.append(r)
            events.append(
                SimEvent(
                    t_s=t,
                    kind="request_dispatched",
                    material=r.material,
                    message=f"{r.id} AMR {i + 1}",
                )
            )
        max_open = max(max_open, len(queue) + len(in_transit))

        if step == steps:
            for m in materials.values():
                m.samples.append(round(m.stock, 2))
                m.ttso.append(0.0)
            break
        for m in materials.values():
            if step % sample_every == 0:
                m.samples.append(round(m.stock, 2))
                m.ttso.append(time_to_stockout_s(m, step, horizon_s))
            need = m.used[step]
            if need <= 0:
                continue
            if m.stock < need - 1e-9:
                stockout_s += STEP_S * (1 - m.stock / need)
                if not m.stocked_out:
                    stockouts += 1
                    events.append(
                        SimEvent(
                            t_s=t,
                            kind="stockout",
                            material=m.policy.id,
                            message="Stock-out – line stop",
                        )
                    )
                m.stocked_out, m.stock = True, 0.0
            else:
                m.stocked_out = False
                m.stock -= need

    t_s = (
        [i * SAMPLE_S for i in range(len(next(iter(materials.values())).samples))]
        if materials
        else []
    )
    if materials:
        t_s[-1] = horizon_s
    windows = changeover_windows(slots, bom, params)
    for w in windows:
        events += [
            SimEvent(
                t_s=w.prep_start_s,
                kind="changeover_prep",
                variant=w.to_variant,
                message=f"Prepare {len(w.changed_families)} families",
            ),
            SimEvent(
                t_s=w.start_s,
                kind="changeover_start",
                variant=w.to_variant,
                message=f"{w.from_variant} → {w.to_variant}",
            ),
            SimEvent(
                t_s=w.end_s,
                kind="changeover_end",
                variant=w.to_variant,
                message=f"Line running {w.to_variant}",
            ),
        ]
    events.sort(key=lambda e: e.t_s)

    return SimulationResult(
        params=params,
        horizon_s=horizon_s,
        sample_s=SAMPLE_S,
        t_s=t_s,
        series=[
            MaterialSeries(
                material=m.policy.id,
                family=m.policy.family,
                min=m.policy.min,
                max=m.policy.max,
                stock=m.samples,
                time_to_stockout_s=m.ttso,
            )
            for m in materials.values()
        ],
        events=events,
        requests=requests,
        timeline=[
            TimelineSlot(
                start_s=s.start_s,
                end_s=s.end_s,
                kind=s.kind,
                variant=s.variant.type,
                qty=round(s.qty, 2),
            )
            for s in slots
        ],
        changeovers=windows,
        kpis=SimKpis(
            stockouts=stockouts,
            stockout_s=round(stockout_s, 1),
            requests_total=len(requests),
            line_stop_risks=sum(r.slack_s < 0 for r in requests),
            min_slack_s=min((r.slack_s for r in requests), default=0.0),
            max_open_requests=max_open,
            amr_fleet=fleet,
            amr_utilisation=round(busy_s / horizon_s / fleet, 3) if fleet else 0.0,
        ),
    )
