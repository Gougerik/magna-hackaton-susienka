"""Predefined test scenarios and how they modify params and the plan (shared by api and ai)."""

import json
from functools import lru_cache

from app.data import DATA_DIR
from app.domain.models import PlanSlot, Scenario, ScenarioParams
from app.engine.mix import shift_mix

SCENARIOS_FILE = DATA_DIR / "scenarios.json"


class UnknownScenarioError(LookupError):
    """Scenario id not present in `scenarios.json`."""


@lru_cache
def load_scenarios() -> list[Scenario]:
    return [Scenario.model_validate(s) for s in json.loads(SCENARIOS_FILE.read_text())]


def apply_scenario(
    scenario_id: str | None, params: ScenarioParams, plan: list[PlanSlot]
) -> tuple[ScenarioParams, list[PlanSlot], Scenario | None]:
    """Scenario params first, then fields set on `params`; mix change applied to the plan.

    Raises `UnknownScenarioError` for an unknown id and `ValueError` for an invalid mix.
    """
    if scenario_id is None:
        return params, plan, None
    scenario = next((s for s in load_scenarios() if s.id == scenario_id), None)
    if scenario is None:
        raise UnknownScenarioError(f"Unknown scenario '{scenario_id}'")
    merged = scenario.params.model_copy(update=params.model_dump(exclude_unset=True))
    if scenario.mix_from_variant and scenario.mix_to_variant:
        plan = shift_mix(
            plan, scenario.mix_from_variant, scenario.mix_to_variant, scenario.mix_share
        )
    return merged, plan, scenario
