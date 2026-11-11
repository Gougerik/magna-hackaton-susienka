import pytest
from pydantic import ValidationError

from app.domain.models import BomLine, Material, PlanSlot, ScenarioParams, Variant


def test_scenario_params_use_assignment_defaults():
    params = ScenarioParams()

    assert params.jph == 55
    assert params.availability == 0.995
    assert params.sigma_lt_ratio == 0.25
    assert params.amr_speed_mps == pytest.approx(4 / 3.6)
    assert params.amr_load_s == params.amr_unload_s == 30
    assert params.amr_capacity_stacks == 2
    assert params.amr_distance_m == 200
    assert params.tier2_distance_m == 200
    assert params.amr_utilisation == 0.85
    assert params.changeover_s == 20 * 60
    assert params.changeover_reserve_s == 5 * 60
    assert params.shift_s == 12 * 60 * 60
    assert params.break_s == 30 * 60
    assert params.line_slot_stacks == 1
    assert (params.basket_width_m, params.basket_depth_m, params.basket_height_m) == (
        0.630,
        0.430,
        0.135,
    )


@pytest.mark.parametrize(
    "values",
    [{"break_s": 12 * 3600}, {"shift_s": 13 * 3600}, {"shift_s": 600, "break_s": 900}],
)
def test_scenario_params_reject_shifts_that_do_not_fit_the_day(values):
    with pytest.raises(ValidationError):
        ScenarioParams(**values)


def test_import_models_connect_variant_material_bom_and_plan_slot():
    variant = Variant(type="56 H2", drive="FWD")
    material = Material(
        id="IS2 (2_56)", family="IS2", pcs_per_stack=64, current_stacks=3
    )
    bom_line = BomLine(variant=variant, family=material.family, material=material.id)
    plan_slot = PlanSlot(
        line="Line 2",
        day="Tuesday",
        shift="D",
        seq=1,
        variant=variant,
        packaging="Steel rack",
        qty=550,
    )

    assert bom_line.qty == 1
    assert plan_slot.variant == bom_line.variant
    assert plan_slot.packaging == "Steel rack"


@pytest.mark.parametrize(
    ("model", "values"),
    [
        (Material, {"id": "IS2", "family": "IS2", "pcs_per_stack": 0}),
        (
            BomLine,
            {
                "variant": {"type": "56 H2", "drive": "FWD"},
                "family": "IS2",
                "material": "IS2",
                "qty": 0,
            },
        ),
        (
            PlanSlot,
            {
                "line": "Line 2",
                "day": "Tuesday",
                "shift": "D",
                "seq": 0,
                "variant": {"type": "56 H2", "drive": "FWD"},
                "packaging": "Steel rack",
                "qty": 1,
            },
        ),
    ],
)
def test_import_models_reject_non_positive_stack_capacity_or_quantity(model, values):
    with pytest.raises(ValidationError):
        model.model_validate(values)
