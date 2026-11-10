import pytest

from app.domain.models import ScenarioParams
from app.engine.layout import supermarket_layout
from app.engine.policy import material_policy


def test_layout_uses_basket_dimensions_and_includes_aisles():
    params = ScenarioParams(basket_width_m=0.5, basket_depth_m=0.4)
    policy = material_policy("IS1 (2_XX)", "IS1", 55, 108, params)
    unused = material_policy("G2/Rev (2_34)", "G2/Rev", 0, 112, params)

    summary = supermarket_layout([policy, unused], params, changeover_positions=2)

    # IS1 block: 3 columns × 2 rows; changeover block wraps to a second lane
    # because 1.5 × 3.1 m is closer to square than 2.0 × 0.8 m.
    assert summary.positions == 7
    assert summary.width_m == pytest.approx(1.5)
    assert summary.depth_m == pytest.approx(3.1)
    assert summary.area_m2 == pytest.approx(4.65)
    assert summary.amr_fleet == 1
    assert [(p.kind, p.material) for p in summary.layout] == [
        *(("full", policy.id),) * 3,
        *(("empty", policy.id),) * 2,
        *(("changeover", None),) * 2,
    ]
    expected = [(0, 0), (0, 0.4), (0.5, 0), (0.5, 0.4), (1, 0), (0, 2.3), (0, 2.7)]
    for position, (x, y) in zip(summary.layout, expected, strict=True):
        assert (position.x, position.y) == pytest.approx((x, y))


def test_materials_of_one_family_share_a_block():
    params = ScenarioParams()
    g4a = material_policy("G4 (2_56)", "G4", 30, 48, params)
    g4b = material_policy("G4 (2_46)", "G4", 25, 48, params)
    is1 = material_policy("IS1 (2_XX)", "IS1", 55, 108, params)

    layout = supermarket_layout([g4a, is1, g4b], params).layout

    # Both G4 materials form one block before IS1, despite the policy order.
    order = [p.material for p in layout]
    g4 = order[: order.index(is1.id)]
    assert set(g4) == {g4a.id, g4b.id}
    g4_block = [p for p in layout if p.material in g4]
    assert len({p.y for p in g4_block}) == 2  # one lane, two back-to-back rows
    columns = sorted({round(p.x / params.basket_width_m) for p in g4_block})
    assert columns == list(range(columns[0], columns[0] + len(columns)))


def test_standard_sized_layout_is_close_to_square():
    params = ScenarioParams()
    policies = [
        material_policy(f"M{i}", f"F{i % 11}", 55, 48, params) for i in range(40)
    ]

    summary = supermarket_layout(policies, params, changeover_positions=8)

    assert 1 / 3 <= summary.width_m / summary.depth_m <= 3
    assert summary.area_m2 == pytest.approx(summary.width_m * summary.depth_m)
    occupied = {(round(p.x, 6), round(p.y, 6)) for p in summary.layout}
    assert len(occupied) == summary.positions
    assert all(
        p.x + p.width <= summary.width_m + 1e-9
        and p.y + p.depth <= summary.depth_m + 1e-9
        for p in summary.layout
    )


def test_stacking_keeps_full_and_empty_stacks_separate():
    params = ScenarioParams(amr_capacity_stacks=1)
    policy = material_policy("IS1 (2_XX)", "IS1", 55, 108, params)

    summary = supermarket_layout([policy], params, stacks_per_position=3)

    # Two full stacks and one empty need two positions even when three stacks fit.
    assert [position.kind for position in summary.layout] == ["full", "empty"]
    assert summary.area_m2 == pytest.approx(0.5418)


def test_no_demand_or_changeover_yields_no_floor_area():
    params = ScenarioParams()
    summary = supermarket_layout([], params)

    assert summary.layout == []
    assert summary.positions == 0
    assert summary.width_m == summary.depth_m == summary.area_m2 == 0
    assert summary.amr_fleet == 0
