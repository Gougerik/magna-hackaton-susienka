import pytest

from app.domain.models import ScenarioParams
from app.engine.layout import supermarket_layout
from app.engine.policy import material_policy


def test_layout_uses_basket_dimensions_and_includes_aisles():
    params = ScenarioParams(basket_width_m=0.5, basket_depth_m=0.4)
    policy = material_policy("IS1 (2_XX)", "IS1", 55, 108, params)
    unused = material_policy("G2/Rev (2_34)", "G2/Rev", 0, 112, params)

    summary = supermarket_layout([policy, unused], params, changeover_positions=2)

    assert summary.positions == 7
    assert summary.width_m == pytest.approx(2.5)
    assert summary.depth_m == pytest.approx(2.3)
    assert summary.area_m2 == pytest.approx(5.75)
    assert summary.amr_fleet == 1
    assert [(p.kind, p.material) for p in summary.layout] == [
        *(("full", policy.id),) * 3,
        *(("empty", policy.id),) * 2,
        *(("changeover", None),) * 2,
    ]
    assert (summary.layout[4].x, summary.layout[4].y) == pytest.approx((2, 0))
    assert (summary.layout[5].x, summary.layout[5].y) == pytest.approx((0, 1.9))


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
