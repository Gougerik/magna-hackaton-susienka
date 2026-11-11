from app.domain.models import BomLine, ScenarioParams, Variant
from app.engine.line_side import (
    changed_families,
    changeover_zone_families,
    families,
    line_side_slots,
    variant_sequence,
)
from tests.engine.test_consumption import STANDARD, make_plan

DEFAULT = ScenarioParams()
G2_REV = {"34", "35", "46"}  # storage has no G2/Rev (2_56) – mentors MAG-19


def converter_rows(vtype: str) -> list[BomLine]:
    """BOM like Prevodník + G1/G2-Rev: number part `56`, suffix part `N2`."""
    nn, suffix = vtype[:2], vtype.replace(" ", "")[2:]
    materials = {
        "IS1": "IS1 (2_XX)",
        "IS2": f"IS2 (2_{nn})",
        "OS1": f"OS1 ({suffix})",
        "OS2": f"OS2 ({suffix})",
        "GRev": "GRev (2_XX)",
        "G3": f"G3 (2_{nn})",
        "G3-5/7": f"G3-5/7 (2_{nn})",
        "G4": f"G4 (2_{nn})",
        "G5": f"G5 (2_{nn})",
        "G6": f"G6 (2_{nn})",
        "G7": f"G7 (2_{nn})",
        "G1": "G1 (2_XX)",
    }
    if nn in G2_REV:
        materials["G2/Rev"] = f"G2/Rev (2_{nn})"
    variant = Variant(type=vtype, drive="-")
    return [
        BomLine(variant=variant, family=f, material=m) for f, m in materials.items()
    ]


BOM = [
    row
    for v in ["46 N2", "56 N2", "56 C2", "56 M2", "56 H2"]
    for row in converter_rows(v)
]
PLAN = make_plan(STANDARD)


def test_thirteen_families_in_converter_order():
    fams = families(BOM)
    assert len(fams) == 13
    assert fams[:3] == ["IS1", "IS2", "OS1"]
    assert fams[-1] == "G2/Rev"


def test_changed_families_between_real_variant_pairs():
    assert changed_families("56 N2", "56 H2", BOM) == ["OS1", "OS2"]
    big = changed_families("56 N2", "46 N2", BOM)
    assert big == ["IS2", "G3", "G3-5/7", "G4", "G5", "G6", "G7", "G2/Rev"]
    assert changed_families("56 N2", "56 N2", BOM) == []


def test_variant_sequence_follows_plan_order():
    seq = variant_sequence(PLAN)
    assert seq[:3] == ["56 N2", "56 C2", "56 M2"]
    # 46 N2 runs Tue→Wed and Fri→Sat across the day boundary → collapsed, two entries
    assert seq.count("46 N2") == 2


def test_changeover_zone_sized_for_largest_change():
    assert changeover_zone_families(PLAN, BOM) == 8
    assert changeover_zone_families([], BOM) == 0


def test_slots_for_running_and_next_variant():
    slots = line_side_slots("56 N2", "46 N2", PLAN, BOM, DEFAULT)
    family_slots = [s for s in slots if s.kind == "family"]
    assert len(family_slots) == 13
    by_family = {s.family: s for s in family_slots}
    assert by_family["IS2"].material == "IS2 (2_56)"
    assert by_family["IS2"].next_material == "IS2 (2_46)"
    assert by_family["IS2"].next_variant == "46 N2"
    assert by_family["OS1"].next_material is None  # same OS1 (N2)
    assert by_family["G2/Rev"].material is None  # 56 has no G2/Rev
    assert by_family["G2/Rev"].stacks == 0
    assert by_family["G2/Rev"].next_material == "G2/Rev (2_46)"
    zone = slots[-1]
    assert (zone.kind, zone.stacks, zone.variant) == ("changeover", 8, "56 N2")
    assert all(s.distance_m == 0 for s in slots)  # Line-2 SM at the line


def test_slot_capacity_param_scales_stacks():
    params = ScenarioParams(line_slot_stacks=2)
    slots = line_side_slots("46 N2", None, PLAN, BOM, params)
    assert slots[0].stacks == 2
    assert slots[-1].stacks == 16
    assert all(s.next_material is None for s in slots)
