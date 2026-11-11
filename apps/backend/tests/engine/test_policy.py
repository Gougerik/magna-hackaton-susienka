import json
import math
from pathlib import Path

import pytest

from app.domain.models import ScenarioParams
from app.engine.policy import (
    line_trigger,
    material_policy,
    request_after_s,
    round_up_to_stacks,
    safety_stock,
    service_z,
)

GOLDEN = json.loads(
    (Path(__file__).parents[1] / "golden" / "minmax_standard_mix.json").read_text()
)
DEFAULT = ScenarioParams()


def test_z_for_99_5_percent():
    assert service_z(0.995) == pytest.approx(2.576, abs=1e-3)


@pytest.mark.parametrize("row", GOLDEN["materials"], ids=lambda r: r["material"])
def test_policy_matches_hand_calculated_golden_values(row):
    p = material_policy(
        row["material"],
        row["family"],
        row["demand_per_hour"],
        row["pieces_per_stack"],
        DEFAULT,
    )
    assert p.lead_time_s == pytest.approx(GOLDEN["assumptions"]["lead_time_seconds"])
    assert p.lead_time_demand == pytest.approx(row["lead_time_consumption"], rel=1e-6)
    # golden uses z rounded to 2.576, engine uses the exact inverse normal
    assert p.safety_stock == pytest.approx(row["safety_stock"], rel=1e-3)
    assert p.min == row["min"]
    assert p.max == row["max"]
    assert p.stacks_full == row["full_stacks"]
    assert p.stacks_empty == row["empty_stacks"]
    assert request_after_s(p.max, p.min, p.demand_per_h) == pytest.approx(
        row["request_time_seconds"], rel=1e-6
    )


def test_round_up_to_stacks_exact_multiple_and_remainder():
    assert round_up_to_stacks(64, 64) == 64
    assert round_up_to_stacks(64.01, 64) == 128
    assert round_up_to_stacks(0, 64) == 0


@pytest.mark.parametrize(
    ("demand", "min_qty", "full_stacks"), [(512, 64, 3), (513, 128, 4)]
)
def test_policy_stack_boundary(demand, min_qty, full_stacks):
    params = ScenarioParams(amr_delay_s=30, sigma_lt_ratio=0)
    policy = material_policy("IS2 (2_56)", "IS2", demand, 64, params)

    assert policy.min == min_qty
    assert policy.max == min_qty + 128
    assert policy.stacks_full == full_stacks
    assert policy.stacks_empty == 2


def test_higher_availability_increases_safety_stock():
    low = safety_stock(44.5, 420, ScenarioParams(availability=0.95))
    high = safety_stock(44.5, 420, ScenarioParams(availability=0.999))
    assert high > low


def test_amr_delay_raises_min_when_it_crosses_a_stack():
    fast = material_policy("X", "G4", 300, 48, DEFAULT)
    slow = material_policy("X", "G4", 300, 48, ScenarioParams(amr_delay_s=600))
    assert slow.lead_time_s > fast.lead_time_s
    assert slow.min > fast.min


def test_zero_demand_gives_no_stock():
    p = material_policy("OS1 (A)", "OS1", 0, 96, DEFAULT)
    assert (p.min, p.max, p.stacks_full, p.stacks_empty) == (0, 0, 0, 0)
    assert request_after_s(p.max, p.min, 0) == math.inf


def test_max_is_min_plus_one_amr_batch():
    p = material_policy(
        "IS2 (2_56)", "IS2", 44.5, 64, ScenarioParams(amr_capacity_stacks=1)
    )
    assert p.max - p.min == 64


def test_line_trigger_covers_one_tier2_delivery_plus_safety_stock():
    # hand check: T = 30 + 0 / (4 / 3.6) + 30 = 60 s (Line-2 SM at the line)
    # IS2: 44.5 × 60/3600 = 0.74 + 2.576 × 0.25 × 60/3600 × 44.5 = 0.48 → 1.22 → 2
    # G1:  55 × 60/3600 = 0.92 + 2.576 × 0.25 × 60/3600 × 55 = 0.59 → 1.51 → 2
    assert material_policy("IS2 (2_56)", "IS2", 44.5, 64, DEFAULT).line_trigger == 2
    assert line_trigger(55, 108, DEFAULT) == 2
    # with a 200 m hop: T = 240 s → G1 6.03 → 7
    assert line_trigger(55, 108, ScenarioParams(tier2_distance_m=200)) == 7


def test_line_trigger_grows_with_the_hop_and_stays_within_the_slot():
    near = line_trigger(55, 108, DEFAULT)
    far = line_trigger(55, 108, ScenarioParams(tier2_distance_m=1000))
    assert near < 7 < far
    assert line_trigger(5000, 10, DEFAULT) == 10
    assert line_trigger(0, 64, DEFAULT) == 0
