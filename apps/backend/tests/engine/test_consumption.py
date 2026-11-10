import itertools
import json
from pathlib import Path

import pytest

from app.domain.models import BomLine, PlanSlot, ScenarioParams, Variant
from app.engine.consumption import (
    average_demand_per_h,
    consumption,
    expand_plan,
    per_day,
    shift_windows,
    unmapped_variants,
)
from app.engine.policy import material_policy

DEFAULT = ScenarioParams()
GOLDEN = json.loads(
    (Path(__file__).parents[1] / "golden" / "minmax_standard_mix.json").read_text()
)
LSD = "LSD -AWD"

# Line 2 weekly plan from the bundled xlsx without the `Carton NEW` rows (as in MAG-20).
# Monday is empty: quantities sit under the next day's header (see importer, MAG-16).
STANDARD = [
    ("Tuesday", "D", 1, "56 N2", "AWD", 550),
    ("Wednesday", "D+N", 2, "56 C2", "FWD", 160),
    ("Wednesday", "D+N", 3, "56 M2", "FWD", 140),
    ("Wednesday", "D+N", 4, "56 N2", "AWD", 330),
    ("Wednesday", "D+N", 5, "46 N2", LSD, 210),
    ("Thursday", "N", 1, "46 N2", LSD, 130),
    ("Thursday", "N", 2, "56 N2", "AWD", 100),
    ("Thursday", "N", 3, "56 C2", "AWD", 190),
    ("Thursday", "N", 4, "56 H2", "FWD", 130),
    ("Saturday", "D", 1, "56 H2", "FWD", 120),
    ("Saturday", "D", 2, "56 M2", "FWD", 130),
    ("Saturday", "D", 3, "56 H2", "FWD", 100),
    ("Saturday", "D", 4, "56 N2", "AWD", 100),
    ("Saturday", "D", 5, "46 N2", LSD, 60),
    ("Sunday", "D+N", 2, "46 N2", LSD, 230),
    ("Sunday", "D+N", 4, "56 N2", "AWD", 620),
]


def make_plan(rows):
    return [
        PlanSlot(
            line="2",
            day=day,
            shift=shift,
            seq=seq,
            variant=Variant(type=vtype, drive=drive),
            packaging="Steel rack",
            qty=qty,
        )
        for day, shift, seq, vtype, drive, qty in rows
    ]


def make_bom():
    lines = []
    for vtype, is2, os1 in [
        ("56 N2", "IS2 (2_56)", "OS1 (N2)"),
        ("56 C2", "IS2 (2_56)", "OS1 (C2)"),
        ("56 M2", "IS2 (2_56)", "OS1 (M2)"),
        ("56 H2", "IS2 (2_56)", "OS1 (H2)"),
        ("46 N2", "IS2 (2_46)", "OS1 (N2)"),
    ]:
        variant = Variant(type=vtype, drive="-")
        lines += [
            BomLine(variant=variant, family="IS2", material=is2),
            BomLine(variant=variant, family="OS1", material=os1),
        ]
    return lines


PLAN, BOM = make_plan(STANDARD), make_bom()


def test_material_used_only_by_unplanned_variant_needs_no_stacks():
    material = "IS2 (2_34)"
    unused = BomLine(
        variant=Variant(type="34 M2", drive="FWD"), family="IS2", material=material
    )
    demand = average_demand_per_h(PLAN, [*BOM, unused], DEFAULT)

    assert material not in demand
    policy = material_policy(material, "IS2", demand.get(material, 0), 64, DEFAULT)
    assert (policy.min, policy.max, policy.stacks_full, policy.stacks_empty) == (
        0,
        0,
        0,
        0,
    )


def test_day_shift_windows_remove_mid_shift_break():
    assert shift_windows("Monday", "D", DEFAULT) == [
        (21600, 42300),
        (44100, 64800),
    ]


def test_night_and_double_shift_windows():
    assert shift_windows("Tuesday", "N", DEFAULT)[0][0] == 86400 + 64800
    assert len(shift_windows("Tuesday", "D+N", DEFAULT)) == 4


def test_first_run_starts_tuesday_at_six_and_continues_after_break():
    timeline = expand_plan(PLAN, DEFAULT)
    tuesday = [s for s in timeline if s.end_s <= 2 * 86400]
    assert tuesday[0].start_s == 86400 + 21600
    # 550 gearboxes at 55 JPH = 10 h of production + 0.5 h break
    assert tuesday[-1].end_s == pytest.approx(86400 + 59400)


def test_timeline_builds_whole_plan_with_changeovers_between_variants():
    timeline = expand_plan(PLAN, DEFAULT)
    built = sum(s.qty for s in timeline if s.kind == "production")
    assert built == pytest.approx(3300)
    changeovers = [s for s in timeline if s.kind == "changeover"]
    assert sum(s.end_s - s.start_s for s in changeovers) == pytest.approx(12 * 1200)
    starts = [s.start_s for s in timeline]
    assert starts == sorted(starts)
    assert all(a.end_s <= b.start_s + 1e-6 for a, b in itertools.pairwise(timeline))


def test_no_changeover_when_variant_continues_into_next_day():
    timeline = expand_plan(PLAN, DEFAULT)
    tue_to_wed = [
        s
        for s in timeline
        if s.kind == "changeover" and 3 * 86400 < s.start_s < 4 * 86400
    ]
    # Wednesday ends and Thursday starts with 46 N2; first Thursday changeover is after it
    assert all(s.variant.type != "46 N2" for s in tue_to_wed)


def test_hourly_consumption_totals_match_plan_and_line_rate():
    hourly = consumption(expand_plan(PLAN, DEFAULT), BOM)
    assert sum(hourly["IS2 (2_56)"]) == pytest.approx(2670)
    assert sum(hourly["OS1 (M2)"]) == pytest.approx(270)
    assert max(hourly["IS2 (2_56)"]) <= 55 + 1e-6
    assert hourly["IS2 (2_56)"][24 + 6] == pytest.approx(55)


def test_daily_aggregate():
    days = per_day(consumption(expand_plan(PLAN, DEFAULT), BOM)["IS2 (2_56)"])
    assert days[0] == 0  # Monday not planned
    assert days[1] == pytest.approx(550)
    # calendar days: Thursday night shift runs until Friday 06:00
    assert days[4] > 0


@pytest.mark.parametrize("row", GOLDEN["materials"], ids=lambda r: r["material"])
def test_average_demand_matches_golden(row):
    demand = average_demand_per_h(PLAN, BOM, DEFAULT)
    assert demand[row["material"]] == pytest.approx(row["demand_per_hour"], rel=1e-6)


def test_mix_change_moves_demand_between_materials():
    rows = [r for r in STANDARD if not (r[0] == "Sunday" and r[3] == "56 N2")]
    rows += [("Sunday", "D+N", 4, "46 N2", LSD, 620)]
    base = average_demand_per_h(PLAN, BOM, DEFAULT)
    changed = average_demand_per_h(make_plan(rows), BOM, DEFAULT)
    assert changed["IS2 (2_56)"] < base["IS2 (2_56)"]
    assert changed["IS2 (2_46)"] > base["IS2 (2_46)"]


def test_higher_jph_shortens_production():
    slow = expand_plan(PLAN, DEFAULT)[-1].end_s
    fast = expand_plan(PLAN, ScenarioParams(jph=60))[-1].end_s
    assert fast < slow


def test_plan_exceeding_shift_time_raises():
    with pytest.raises(ValueError, match="exceeds"):
        expand_plan(make_plan([("Sunday", "D", 1, "56 N2", "AWD", 700)]), DEFAULT)


def test_unmapped_variants_and_empty_plan():
    plan = make_plan([("Monday", "D", 1, "12N", "-", 10)])
    assert unmapped_variants(plan, BOM) == ["12N"]
    assert consumption(expand_plan(plan, DEFAULT), BOM) == {}
    assert average_demand_per_h([], BOM, DEFAULT) == {}


def test_fixture_matches_imported_plan_csv():
    from app.data import load_data

    imported = [(s.day, s.seq, s.variant.type, s.qty) for s in load_data().plan]
    assert imported == [(d, q, t, n) for d, _, q, t, _, n in STANDARD]
