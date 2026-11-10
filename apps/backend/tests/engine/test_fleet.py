import pytest

from app.domain.models import ScenarioParams
from app.engine.fleet import amr_fleet, amr_trips_per_h, amr_utilisation, stacks_per_h
from app.engine.policy import material_policy

DEFAULT = ScenarioParams()


def policies(jph_share: float, params: ScenarioParams):
    """13 families at the line rate, typical 64–125 pcs per stack."""
    pcs = [125, 64, 96, 96, 78, 48, 48, 48, 48, 48, 48, 108, 112]
    return [
        material_policy(f"M{i}", f"F{i}", params.jph * jph_share, n, params)
        for i, n in enumerate(pcs)
    ]


def test_stacks_and_trips_per_hour():
    ps = [material_policy("A", "IS2", 64, 64, DEFAULT)]
    assert stacks_per_h(ps) == pytest.approx(1)
    assert amr_trips_per_h(ps, DEFAULT) == pytest.approx(0.5)


def test_standard_line_rate_needs_one_amr():
    trips = amr_trips_per_h(policies(1, DEFAULT), DEFAULT)
    # Σ 55/pcs ≈ 11.0 stacks/h → 5.5 trips/h × 420 s ≈ 0.64 AMR-hours/h → 1 AMR at 85 %
    assert trips == pytest.approx(5.515, abs=0.01)
    assert amr_fleet(trips, DEFAULT) == 1


def test_fleet_formula_rounds_up():
    # 10 trips/h × 420 s = 1.1667 h/h; / 0.85 = 1.37 → 2
    assert amr_fleet(10, DEFAULT) == 2
    assert amr_fleet(7.2, DEFAULT) == 1  # 0.84 busy h/h, just under 0.85


def test_higher_jph_and_amr_delay_increase_fleet():
    base = amr_fleet(amr_trips_per_h(policies(1, DEFAULT), DEFAULT), DEFAULT)
    fast = ScenarioParams(jph=150)
    assert amr_fleet(amr_trips_per_h(policies(1, fast), fast), fast) > base
    slow = ScenarioParams(amr_delay_s=600)
    assert amr_fleet(10, slow) > amr_fleet(10, DEFAULT)


def test_zero_demand_needs_no_amr():
    assert amr_fleet(0, DEFAULT) == 0
    assert stacks_per_h([material_policy("A", "IS2", 0, 64, DEFAULT)]) == 0


def test_utilisation_of_fleet():
    assert amr_utilisation(10, 2, DEFAULT) == pytest.approx(10 * 420 / 3600 / 2)
    assert amr_utilisation(10, 0, DEFAULT) == 0
