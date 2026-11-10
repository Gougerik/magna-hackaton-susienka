"""Line-side points of use and changeover zone (mandatory calculation 7, D20).

One slot per material family holds `line_slot_stacks` stacks of the running variant's
material. A shared changeover zone stages the new materials of the next variant; it is sized
for the largest number of families that change between two consecutive variants in the plan.
"""

from app.domain.models import BomLine, LineSideSlot, PlanSlot, ScenarioParams
from app.engine.consumption import DAYS


def families(bom: list[BomLine]) -> list[str]:
    """Material families in converter order (first appearance)."""
    return list(dict.fromkeys(line.family for line in bom))


def materials_of(variant_type: str, bom: list[BomLine]) -> dict[str, str]:
    """Family → material used by a variant type."""
    return {
        line.family: line.material for line in bom if line.variant.type == variant_type
    }


def changed_families(variant_a: str, variant_b: str, bom: list[BomLine]) -> list[str]:
    """Families whose material differs between two variants (incl. used by only one)."""
    a, b = materials_of(variant_a, bom), materials_of(variant_b, bom)
    return [f for f in families(bom) if a.get(f) != b.get(f)]


def variant_sequence(plan: list[PlanSlot]) -> list[str]:
    """Variant types in production order, consecutive duplicates collapsed."""
    ordered = sorted(plan, key=lambda s: (DAYS.index(s.day), s.seq))
    sequence: list[str] = []
    for slot in ordered:
        if not sequence or sequence[-1] != slot.variant.type:
            sequence.append(slot.variant.type)
    return sequence


def changeover_zone_families(plan: list[PlanSlot], bom: list[BomLine]) -> int:
    """Max number of families changing at any changeover of the plan."""
    seq = variant_sequence(plan)
    return max(
        (len(changed_families(a, b, bom)) for a, b in zip(seq, seq[1:], strict=False)),
        default=0,
    )


def line_side_slots(
    variant: str,
    next_variant: str | None,
    plan: list[PlanSlot],
    bom: list[BomLine],
    params: ScenarioParams,
) -> list[LineSideSlot]:
    """Slots for the running variant plus the shared changeover zone."""
    current = materials_of(variant, bom)
    upcoming = materials_of(next_variant, bom) if next_variant else {}
    changed = (
        set(changed_families(variant, next_variant, bom)) if next_variant else set()
    )
    slots = [
        LineSideSlot(
            id=f"slot-{family}",
            kind="family",
            family=family,
            material=current.get(family),
            next_material=upcoming.get(family) if family in changed else None,
            variant=variant if family in current else None,
            next_variant=next_variant if family in changed else None,
            stacks=params.line_slot_stacks if family in current else 0,
            distance_m=params.tier2_distance_m,
        )
        for family in families(bom)
    ]
    slots.append(
        LineSideSlot(
            id="changeover",
            kind="changeover",
            variant=variant,
            next_variant=next_variant,
            stacks=changeover_zone_families(plan, bom) * params.line_slot_stacks,
            distance_m=params.tier2_distance_m,
        )
    )
    return slots
