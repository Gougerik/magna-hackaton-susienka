import time
from itertools import accumulate

import pytest

from app.data import load_data
from app.domain.models import AmrRequest, BomLine, ScenarioParams, Variant
from app.engine import pipeline
from app.engine.consumption import TimeSlot
from app.engine.policy import material_policy
from app.sim.simulation import (
    STEP_S,
    _Material,
    delivery_s,
    next_request,
    simulate,
    time_to_stockout_s,
)

DATA = load_data()
DEFAULT = ScenarioParams()
V = Variant(type="56 H2", drive="FWD")


def run(params: ScenarioParams = DEFAULT, **kw):
    return pipeline.simulation(DATA.plan, DATA.bom, DATA.materials, params, **kw)


def test_standard_week_has_no_stockout():
    r = run()
    assert r.kpis.stockouts == 0
    assert r.kpis.stockout_s == 0
    assert r.kpis.requests_total > 0
    assert r.kpis.amr_fleet == 1
    assert all(len(s.stock) == len(r.t_s) for s in r.series)
    assert all(min(s.stock) >= 0 for s in r.series)
    assert r.t_s[-1] == r.horizon_s


def test_long_amr_delay_causes_stockouts():
    r = run(ScenarioParams(amr_delay_s=3600))
    assert r.kpis.stockouts > 0
    assert any(e.kind == "stockout" for e in r.events)


def test_below_trigger_creates_urgent_request_when_line_starts():
    r = run(low_stock_material="G4 (2_56)", low_stock_ratio=0.02)
    first = next(x for x in r.requests if x.material == "G4 (2_56)")
    assert first.slack_s < 0
    assert first.priority == 1
    assert first.created_s == 30 * 3600  # Tuesday 06:00, first production
    assert r.kpis.line_stop_risks >= 1


def test_week_runs_fast():
    start = time.perf_counter()
    run()
    assert time.perf_counter() - start < 2


def test_changeover_windows_follow_plan():
    first = run().changeovers[0]
    assert (first.from_variant, first.to_variant) == ("56 N2", "56 C2")
    assert first.changed_families == ["OS1", "OS2"]
    assert first.prep_start_s < first.start_s < first.end_s
    assert first.end_s - first.start_s == DEFAULT.changeover_s


def test_delivery_takes_load_drive_unload_and_delay():
    assert delivery_s(DEFAULT) == pytest.approx(240)
    assert delivery_s(ScenarioParams(amr_delay_s=300)) == pytest.approx(540)


def test_time_to_stockout_looks_at_planned_consumption():
    used = [0.0] * 10 + [1.0] * 10  # idle 10 steps, then 1 piece per step
    cum = [0.0, *accumulate(used)]
    m = _Material(policy=None, used=used, cum=cum, stock=3)  # type: ignore[arg-type]
    # steps 10–12 use the 3 pieces, step 13 finds the stock empty
    assert time_to_stockout_s(m, 0, 20 * STEP_S) == 13 * STEP_S
    m.stock = 100
    assert time_to_stockout_s(m, 0, 20 * STEP_S) == 20 * STEP_S


def test_single_amr_serves_requests_one_loop_apart():
    bom = [
        BomLine(variant=V, family="A", material="A", qty=1),
        BomLine(variant=V, family="B", material="B", qty=1),
    ]
    policies = [material_policy(m, m, 55, 10, DEFAULT) for m in ("A", "B")]
    slots = [TimeSlot(0, 3600, "production", V, 55)]
    r = simulate(slots, bom, policies, 1, DEFAULT)
    a, b = r.requests[0], r.requests[1]
    assert a.created_s == b.created_s  # both trigger together
    assert b.dispatched_s - a.dispatched_s == pytest.approx(420)
    assert a.delivered_s - a.dispatched_s == pytest.approx(240)


def test_next_request_takes_lowest_slack_then_oldest():
    def req(rid: str, created: float) -> AmrRequest:
        return AmrRequest(
            id=rid,
            material=rid,
            source="Existing SM",
            destination="Line-2 SM",
            stacks=2,
            reason="replenishment",
            created_s=created,
            due_s=0,
            slack_s=0,
            priority=1,
            status="open",
        )

    old, new, tie = req("old", 0), req("new", 60), req("tie", 120)
    slack = {"old": 900.0, "new": -60.0, "tie": -60.0}
    assert next_request([old, new, tie], lambda r: slack[r.material]) is new


def test_lower_slack_is_served_first_when_both_request_together():
    bom = [
        BomLine(variant=V, family="A", material="A", qty=1),
        BomLine(variant=V, family="B", material="B", qty=1),
    ]
    policies = [material_policy(m, m, 55, 10, DEFAULT) for m in ("A", "B")]
    slots = [TimeSlot(0, 3600, "production", V, 55)]
    r = simulate(slots, bom, policies, 1, DEFAULT, low_stock={"A": 9, "B": 3})
    a, b = r.requests[0], r.requests[1]
    assert (a.material, b.material) == ("A", "B")  # A was queued first
    assert b.slack_s < a.slack_s
    assert b.priority == 1 and a.priority == 2
    assert b.dispatched_s < a.dispatched_s


def test_slack_priority_prevents_stockout_under_amr_delay():
    assert run(ScenarioParams(amr_delay_s=600)).kpis.stockouts == 0
