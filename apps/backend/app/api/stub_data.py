"""Realistic fake responses so the frontend can build against the contract (MAG-10).

Simulation keeps a stub (final contract, simplified logic) until MAG-53. Numbers follow the assignment defaults:
55 JPH, AMR loop ≈ 420 s, Min/Max rounded up to full stacks, Q = 2 stacks.
"""

from app.domain.models import (
    ChatResponse,
    MaterialPolicy,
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
