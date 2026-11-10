"""Production mix change (required test scenario "mix change → stack count impact").

Pure plan transformation: a share of one variant type's volume is built as another variant
type in the same day, shift and sequence position. Stacks only change when a variant
disappears from (or appears in) the plan – see decisions.md assumption 17.
"""

from app.domain.models import PlanSlot


def shift_mix(
    plan: list[PlanSlot], from_type: str, to_type: str, share: float
) -> list[PlanSlot]:
    """Move `share` (0–1) of every `from_type` slot to `to_type`; quantities stay whole."""
    if not 0 <= share <= 1:
        raise ValueError("share must be between 0 and 1")
    target = next((s.variant for s in plan if s.variant.type == to_type), None)
    if target is None:
        raise ValueError(f"Variant '{to_type}' is not in the plan")
    result: list[PlanSlot] = []
    for slot in plan:
        if slot.variant.type != from_type or share == 0:
            result.append(slot)
            continue
        moved = round(slot.qty * share)
        if moved < slot.qty:
            result.append(slot.model_copy(update={"qty": slot.qty - moved}))
        if moved > 0:
            result.append(slot.model_copy(update={"variant": target, "qty": moved}))
    return result
