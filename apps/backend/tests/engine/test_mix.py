import pytest

from app.domain.models import PlanSlot, Variant
from app.engine.mix import shift_mix

A = Variant(type="46 N2", drive="FWD")
B = Variant(type="56 N2", drive="AWD")


def slot(variant: Variant, qty: int, seq: int = 1) -> PlanSlot:
    return PlanSlot(
        line="Line 2",
        day="Tuesday",
        shift="D",
        seq=seq,
        variant=variant,
        packaging="Steel rack",
        qty=qty,
    )


PLAN = [slot(A, 100, 1), slot(B, 50, 2)]


def test_full_shift_replaces_variant_and_keeps_total():
    out = shift_mix(PLAN, "46 N2", "56 N2", 1)
    assert [s.variant for s in out] == [B, B]
    assert sum(s.qty for s in out) == 150
    assert out[0].seq == 1  # same sequence position


def test_partial_shift_splits_slot():
    out = shift_mix(PLAN, "46 N2", "56 N2", 0.3)
    assert [(s.variant.type, s.qty) for s in out] == [
        ("46 N2", 70),
        ("56 N2", 30),
        ("56 N2", 50),
    ]


def test_zero_share_keeps_plan():
    assert shift_mix(PLAN, "46 N2", "56 N2", 0) == PLAN


def test_unknown_target_or_bad_share_raises():
    with pytest.raises(ValueError):
        shift_mix(PLAN, "46 N2", "99 X9", 1)
    with pytest.raises(ValueError):
        shift_mix(PLAN, "46 N2", "56 N2", 1.5)
