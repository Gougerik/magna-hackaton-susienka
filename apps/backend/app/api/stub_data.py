"""Realistic fake responses so the frontend can build against the contract (MAG-10).

Replaced by engine/sim results in MAG-28 and batch 2. Numbers follow the assignment defaults:
55 JPH, AMR loop ≈ 420 s, Min/Max rounded up to full stacks, Q = 2 stacks.
"""

from app.domain.models import (
    AmrRequest,
    ChatResponse,
    LineSideSlot,
    MaterialPolicy,
    MaterialSeries,
    ScenarioParams,
    SimEvent,
    SimKpis,
    SimulationResult,
    SupermarketPosition,
    SupermarketSummary,
    ToolCallRecord,
)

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


def supermarket() -> SupermarketSummary:
    layout: list[SupermarketPosition] = []
    aisle_m = 1.5
    for row, material in enumerate(MATERIALS):
        kinds = ["full"] * material.stacks_full + ["empty"] * material.stacks_empty
        for col, kind in enumerate(kinds):
            layout.append(
                SupermarketPosition(
                    x=col * BASKET_W_M,
                    y=row * (BASKET_D_M + aisle_m),
                    width=BASKET_W_M,
                    depth=BASKET_D_M,
                    kind=kind,
                    material=material.id,
                )
            )
    changeover_y = len(MATERIALS) * (BASKET_D_M + aisle_m)
    for col in range(4):
        layout.append(
            SupermarketPosition(
                x=col * BASKET_W_M,
                y=changeover_y,
                width=BASKET_W_M,
                depth=BASKET_D_M,
                kind="changeover",
            )
        )
    width = max(p.x + p.width for p in layout)
    depth = max(p.y + p.depth for p in layout)
    return SupermarketSummary(
        positions=len(layout),
        area_m2=round(width * depth, 2),
        width_m=round(width, 2),
        depth_m=round(depth, 2),
        amr_fleet=2,
        amr_trips_per_h=6.5,
        amr_cycle_s=420,
        layout=layout,
    )


LINE_SIDE: list[LineSideSlot] = [
    LineSideSlot(
        id="slot-IS1",
        kind="family",
        family="IS1",
        material="IS1 (2_XX)",
        stacks=1,
        distance_m=200,
    ),
    LineSideSlot(
        id="slot-IS2",
        kind="family",
        family="IS2",
        material="IS2 (2_56)",
        next_material="IS2 (2_34)",
        stacks=1,
        distance_m=200,
    ),
    LineSideSlot(
        id="slot-OS1",
        kind="family",
        family="OS1",
        material="OS1 (N2)",
        stacks=1,
        distance_m=200,
    ),
    LineSideSlot(
        id="slot-G4",
        kind="family",
        family="G4",
        material="G4 (2_56)",
        stacks=1,
        distance_m=200,
    ),
    LineSideSlot(
        id="changeover",
        kind="changeover",
        next_material="IS2 (2_34)",
        stacks=2,
        distance_m=200,
    ),
]


def simulation(params: ScenarioParams) -> SimulationResult:
    sample_s = 3600.0
    t_s = [i * sample_s for i in range(WEEK_S // int(sample_s) + 1)]
    series: list[MaterialSeries] = []
    for m in MATERIALS:
        # sawtooth between Max and Min: consume, then refill once Min is reached
        stock, values, ttso = float(m.max), [], []
        for _ in t_s:
            values.append(round(stock, 1))
            ttso.append(min(stock / m.demand_per_h * 3600, WEEK_S))
            stock -= m.demand_per_h
            if stock <= m.min:
                stock += m.max - m.min
        series.append(
            MaterialSeries(material=m.id, stock=values, time_to_stockout_s=ttso)
        )
    requests = [
        AmrRequest(
            id="REQ-0001",
            material="G4 (2_56)",
            source="Existing SM",
            destination="Line-2 SM",
            stacks=2,
            reason="replenishment",
            created_s=5400,
            due_s=6900,
            slack_s=1080,
            priority=1,
            status="delivered",
        ),
        AmrRequest(
            id="REQ-0002",
            material="IS2 (2_34)",
            source="Existing SM",
            destination="Line-2 SM",
            stacks=1,
            reason="changeover",
            created_s=27000,
            due_s=28800,
            slack_s=1380,
            priority=2,
            status="open",
        ),
    ]
    events = [
        SimEvent(t_s=21600, kind="shift_start", message="Day shift starts"),
        SimEvent(
            t_s=28800,
            kind="changeover_start",
            variant="34M2",
            message="Changeover 56 H2 → 34M2",
        ),
        SimEvent(
            t_s=30000,
            kind="changeover_end",
            variant="34M2",
            message="Line running 34M2",
        ),
    ]
    kpis = SimKpis(
        stockouts=0, min_slack_s=1080, max_open_requests=3, amr_utilisation=0.62
    )
    return SimulationResult(
        params=params,
        horizon_s=WEEK_S,
        sample_s=sample_s,
        t_s=t_s,
        series=series,
        events=events,
        requests=requests,
        kpis=kpis,
    )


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
