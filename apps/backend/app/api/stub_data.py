"""Realistic fake responses so the frontend can build against the contract (MAG-10).

Simulation keeps a stub (final contract, simplified logic) until MAG-53. Numbers follow the assignment defaults:
55 JPH, AMR loop ≈ 420 s, Min/Max rounded up to full stacks, Q = 2 stacks.
"""

from app.data import Dataset
from app.domain.models import (
    AmrRequest,
    ChangeoverWindow,
    ChatResponse,
    MaterialPolicy,
    MaterialSeries,
    Scenario,
    ScenarioParams,
    SimEvent,
    SimKpis,
    SimulationResult,
    TimelineSlot,
    ToolCallRecord,
)
from app.engine import pipeline
from app.engine.consumption import TimeSlot, consumption, expand_plan
from app.engine.lead_time import amr_cycle_s, amr_lead_time_s
from app.engine.line_side import changed_families, materials_of

BASKET_W_M = 0.63
BASKET_D_M = 0.43
WEEK_S = 7 * 24 * 3600


def _policy(
    id_: str, family: str, demand_per_h: float, pcs_per_stack: int
) -> MaterialPolicy:
    lead_time_s = 420.0
    lt_demand = demand_per_h * lead_time_s / 3600
    safety = 2.576 * 0.25 * lt_demand
    return MaterialPolicy(
        id=id_,
        family=family,
        demand_per_h=demand_per_h,
        lead_time_s=lead_time_s,
        lead_time_demand=round(lt_demand, 2),
        safety_stock=round(safety, 2),
        min=pcs_per_stack,
        max=3 * pcs_per_stack,
        pcs_per_stack=pcs_per_stack,
        stacks_full=3,
        stacks_empty=2,
    )


MATERIALS: list[MaterialPolicy] = [
    _policy("IS1 (2_XX)", "IS1", 55, 125),
    _policy("IS2 (2_56)", "IS2", 30, 64),
    _policy("IS2 (2_34)", "IS2", 25, 64),
    _policy("OS1 (N2)", "OS1", 20, 96),
    _policy("OS1 (M2)", "OS1", 15, 96),
    _policy("G4 (2_56)", "G4", 30, 48),
]


def simulation(
    data: Dataset, params: ScenarioParams, scenario: Scenario | None = None
) -> SimulationResult:
    """Hourly sawtooth over the real plan timeline – final shape, simplified logic (MAG-42).

    Replaced by the 60 s simulation in `app/sim/` (MAG-53). Stock starts at Max, a request is
    created when stock falls to Min, one AMR batch arrives one lead time later; changeover
    materials are requested `lead time + reserve` before each changeover.
    """
    sample_s = 3600.0
    lead_time = amr_lead_time_s(params)
    policies = pipeline.material_policies(data.plan, data.bom, data.materials, params)
    slots = expand_plan(data.plan, params)
    hourly = consumption(slots, data.bom, sample_s)
    buckets = max((len(v) for v in hourly.values()), default=WEEK_S // int(sample_s))
    t_s = [i * sample_s for i in range(buckets + 1)]

    series: list[MaterialSeries] = []
    requests: list[AmrRequest] = []
    events: list[SimEvent] = []
    stockouts = 0
    for p in policies:
        used = hourly.get(p.id, [0.0] * buckets)
        batch = params.amr_capacity_stacks * p.pcs_per_stack
        stock, arrival = float(p.max), None
        if scenario and scenario.low_stock_material == p.id:
            stock = p.min * scenario.low_stock_ratio
        values, ttso = [], []
        for h, t in enumerate(t_s):
            values.append(round(stock, 1))
            ttso.append(min(stock / p.demand_per_h * 3600, WEEK_S))
            if h == buckets:
                break
            if stock <= p.min and arrival is None:
                arrival = _request(requests, p, params, t, stock, lead_time, t_s[-1])
            if arrival is not None and arrival < t + sample_s:
                stock, arrival = stock + batch, None
                events.append(
                    SimEvent(t_s=t, kind="delivery", material=p.id, message="Delivered")
                )
            stock -= used[h]
            if stock < 0:
                stockouts += 1
                stock = 0.0
                events.append(
                    SimEvent(
                        t_s=t + sample_s,
                        kind="stockout",
                        material=p.id,
                        message="Stock-out – line stop",
                    )
                )
            if stock <= p.min and arrival is None:
                arrival = _request(
                    requests, p, params, t + sample_s, stock, lead_time, t_s[-1]
                )
        series.append(
            MaterialSeries(
                material=p.id,
                family=p.family,
                min=p.min,
                max=p.max,
                stock=values,
                time_to_stockout_s=ttso,
            )
        )

    changeovers = _changeovers(data, params, slots, lead_time, requests, events)
    requests.sort(key=lambda r: (r.created_s, r.slack_s))
    for i, r in enumerate(requests, start=1):
        same_hour = [o for o in requests if o.created_s == r.created_s]
        r.id = r.id or f"REQ-{i:04d}"
        r.priority = 1 + sum(o.slack_s < r.slack_s for o in same_hour)
        events.append(
            SimEvent(
                t_s=r.created_s,
                kind="request_created",
                material=r.material,
                message=f"{r.id} {r.reason}",
            )
        )
    events.sort(key=lambda e: e.t_s)

    fleet = pipeline.supermarket(data.plan, data.bom, data.materials, params).amr_fleet
    busy_s = len(requests) * amr_cycle_s(params)
    kpis = SimKpis(
        stockouts=stockouts,
        stockout_s=stockouts * sample_s,
        requests_total=len(requests),
        line_stop_risks=sum(r.slack_s < 0 for r in requests),
        min_slack_s=min((r.slack_s for r in requests), default=0),
        max_open_requests=max(
            (
                len([o for o in requests if o.created_s == r.created_s])
                for r in requests
            ),
            default=0,
        ),
        amr_fleet=fleet,
        amr_utilisation=round(busy_s / t_s[-1] / fleet, 3) if fleet else 0,
    )
    return SimulationResult(
        params=params,
        horizon_s=t_s[-1],
        sample_s=sample_s,
        t_s=t_s,
        series=series,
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
        changeovers=changeovers,
        kpis=kpis,
    )


def _request(
    requests: list[AmrRequest],
    p: MaterialPolicy,
    params: ScenarioParams,
    created: float,
    stock: float,
    lead_time: float,
    horizon: float,
) -> float:
    """Append a replenishment request at `created`; return its arrival time."""
    arrival = created + lead_time
    to_stockout = stock / p.demand_per_h * 3600
    requests.append(
        AmrRequest(
            id="",
            material=p.id,
            source="Existing SM",
            destination="Line-2 SM",
            stacks=params.amr_capacity_stacks,
            reason="replenishment",
            created_s=created,
            due_s=created + to_stockout,
            slack_s=to_stockout - lead_time,
            priority=1,
            status="delivered" if arrival <= horizon else "in_transit",
            dispatched_s=created,
            delivered_s=arrival,
        )
    )
    return arrival


def _changeovers(
    data: Dataset,
    params: ScenarioParams,
    slots: list[TimeSlot],
    lead_time: float,
    requests: list[AmrRequest],
    events: list[SimEvent],
) -> list[ChangeoverWindow]:
    """One window per variant change; changeover segments split by a break are merged."""
    windows: list[ChangeoverWindow] = []
    previous: str | None = None
    for slot in slots:
        if slot.kind == "production":
            previous = slot.variant.type
            continue
        if windows and windows[-1].end_s == slot.start_s:
            windows[-1].end_s = slot.end_s
            continue
        n = len(windows) + 1
        start = slot.start_s
        windows.append(
            ChangeoverWindow(
                id=f"CO-{n:02d}",
                from_variant=previous or "",
                to_variant=slot.variant.type,
                prep_start_s=max(0, start - lead_time - params.changeover_reserve_s),
                start_s=start,
                end_s=slot.end_s,
                changed_families=changed_families(
                    previous or "", slot.variant.type, data.bom
                ),
                request_ids=[],
            )
        )
    for w in windows:
        new = materials_of(w.to_variant, data.bom)
        old = materials_of(w.from_variant, data.bom)
        for family in w.changed_families:
            for reason, material, created, src, dst in (
                (
                    "changeover",
                    new.get(family),
                    w.prep_start_s,
                    "Existing SM",
                    "Line-2 SM",
                ),
                ("empty_return", old.get(family), w.end_s, "Line-2 SM", "Existing SM"),
            ):
                if material is None:
                    continue
                rid = f"{w.id}-{reason[:2].upper()}-{family}"
                # empties are not urgent: one extra loop of slack
                due = w.start_s if reason == "changeover" else created + 2 * lead_time
                requests.append(
                    AmrRequest(
                        id=rid,
                        material=material,
                        source=src,
                        destination=dst,
                        stacks=params.line_slot_stacks,
                        reason=reason,
                        created_s=created,
                        due_s=due,
                        slack_s=due - created - lead_time,
                        priority=1,
                        status="delivered",
                        dispatched_s=created,
                        delivered_s=created + lead_time,
                        changeover_id=w.id,
                    )
                )
                w.request_ids.append(rid)
        events += [
            SimEvent(
                t_s=w.prep_start_s,
                kind="changeover_prep",
                variant=w.to_variant,
                message=f"Prepare {len(w.changed_families)} families for {w.to_variant}",
            ),
            SimEvent(
                t_s=w.start_s,
                kind="changeover_start",
                variant=w.to_variant,
                message=f"Changeover {w.from_variant} → {w.to_variant}",
            ),
            SimEvent(
                t_s=w.end_s,
                kind="changeover_end",
                variant=w.to_variant,
                message=f"Line running {w.to_variant}",
            ),
        ]
    return windows


def chat(message: str) -> ChatResponse:
    return ChatResponse(
        answer=f"(stub) G4 (2_56) has the lowest slack (18 min). You asked: {message}",
        tool_calls=[
            ToolCallRecord(
                name="get_material_policy",
                arguments={"material": "G4 (2_56)"},
                result=MATERIALS[-1].model_dump(),
            )
        ],
    )
