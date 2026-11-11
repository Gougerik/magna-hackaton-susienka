"""Engine tools the copilot may call: flat JSON schemas (no anyOf / $ref, D8) + executors.

Results are flat dicts with numbers at the top level – the UI renders those numbers,
never the model's text. Errors are returned as `{"error": …}` so the model can recover.
"""

import logging
from typing import Any

from pydantic import ValidationError

from app.data import Dataset
from app.domain.models import MaterialPolicy, ScenarioParams, SimulationResult
from app.engine import pipeline
from app.scenarios import UnknownScenarioError, apply_scenario, load_scenarios

logger = logging.getLogger(__name__)

CRITICAL_MATERIALS = 3

JPH = {"type": "number", "description": "Line rate, gearboxes per hour (default 55)"}
AMR_DELAY = {
    "type": "number",
    "description": "Extra delay in seconds added to every AMR trip (default 0)",
}


def tool_definitions() -> list[dict[str, Any]]:
    """OpenAI `tools` list; scenario ids come from `scenarios.json`."""
    scenarios = load_scenarios()
    return [
        {
            "type": "function",
            "function": {
                "name": "get_material_policy",
                "description": (
                    "Stock policy of one material in the Line 2 supermarket: demand per "
                    "hour, replenishment lead time, safety stock, Min, Max and stacks."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "material": {
                            "type": "string",
                            "description": "Material id like 'G4 (2_56)', or a family like 'G4'",
                        },
                        "jph": JPH,
                        "amr_delay_s": AMR_DELAY,
                    },
                    "required": ["material"],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "simulate_scenario",
                "description": (
                    "Simulate the week for a predefined test scenario and return KPIs "
                    "(stock-outs, line-stop risks, lowest slack, AMR fleet) and the most "
                    "critical materials. Scenarios: "
                    + "; ".join(f"{s.id} = {s.name}" for s in scenarios)
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "scenario_id": {
                            "type": "string",
                            "enum": [s.id for s in scenarios],
                        }
                    },
                    "required": ["scenario_id"],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "what_if",
                "description": (
                    "Recalculate the bundled weekly plan with changed parameters and "
                    "simulate the week: KPIs, supermarket positions, area and AMR fleet."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "jph": JPH,
                        "availability": {
                            "type": "number",
                            "description": "Required material availability, 0.5–1 (default 0.995)",
                        },
                        "amr_delay_s": AMR_DELAY,
                    },
                    "required": [],
                },
            },
        },
    ]


def _params(**overrides: Any) -> ScenarioParams:
    """Only the values the model sent; `None` means "use the default"."""
    return ScenarioParams(**{k: v for k, v in overrides.items() if v is not None})


def _normalise(name: str) -> str:
    return "".join(name.split()).lower()


def _find_material(
    policies: list[MaterialPolicy], name: str
) -> MaterialPolicy | list[str]:
    """Exact id, then id ignoring case/spaces, then the only material of a family."""
    wanted = _normalise(name)
    for policy in policies:
        if _normalise(policy.id) == wanted:
            return policy
    family = [p for p in policies if _normalise(p.family) == wanted]
    if len(family) == 1:
        return family[0]
    if family:
        return [p.id for p in family]
    return [p.id for p in policies if wanted in _normalise(p.id)]


def _kpis(result: SimulationResult) -> dict[str, Any]:
    """Most telling KPIs first (the UI shows the first numbers of a result)."""
    lowest: dict[str, float] = {}
    for request in result.requests:
        lowest[request.material] = min(
            request.slack_s, lowest.get(request.material, float("inf"))
        )
    critical = sorted(lowest.items(), key=lambda item: item[1])[:CRITICAL_MATERIALS]
    kpis = result.kpis
    return {
        "stockouts": kpis.stockouts,
        "line_stop_risks": kpis.line_stop_risks,
        "min_slack_s": kpis.min_slack_s,
        "amr_fleet": kpis.amr_fleet,
        "stockout_s": kpis.stockout_s,
        "max_open_requests": kpis.max_open_requests,
        "requests_total": kpis.requests_total,
        "amr_utilisation": kpis.amr_utilisation,
        "critical_materials": [
            {"material": material, "min_slack_s": slack} for material, slack in critical
        ],
    }


def get_material_policy(
    data: Dataset,
    material: str,
    jph: float | None = None,
    amr_delay_s: float | None = None,
) -> dict[str, Any]:
    params = _params(jph=jph, amr_delay_s=amr_delay_s)
    policies = pipeline.material_policies(data.plan, data.bom, data.materials, params)
    found = _find_material(policies, str(material))
    if isinstance(found, MaterialPolicy):
        return found.model_dump()
    if found:
        return {
            "error": f"'{material}' is ambiguous",
            "candidates": found,
            "hint": "Call get_material_policy again with one id from candidates "
            "(or each of them); simulate_scenario shows which one is critical.",
        }
    return {
        "error": f"Unknown material '{material}'",
        "candidates": [p.id for p in policies],
    }


def simulate_scenario(data: Dataset, scenario_id: str) -> dict[str, Any]:
    params, plan, scenario = apply_scenario(
        str(scenario_id), ScenarioParams(), data.plan
    )
    assert scenario is not None  # apply_scenario raises for unknown ids
    result = pipeline.simulation(
        plan,
        data.bom,
        data.materials,
        params,
        low_stock_materials=scenario.low_stock_materials,
        low_stock_ratio=scenario.low_stock_ratio,
    )
    return {"scenario_id": scenario.id, "scenario": scenario.name, **_kpis(result)}


def what_if(
    data: Dataset,
    jph: float | None = None,
    availability: float | None = None,
    amr_delay_s: float | None = None,
) -> dict[str, Any]:
    params = _params(jph=jph, availability=availability, amr_delay_s=amr_delay_s)
    result = pipeline.simulation(data.plan, data.bom, data.materials, params)
    summary = pipeline.supermarket(data.plan, data.bom, data.materials, params)
    kpis = _kpis(result)
    return {
        "stockouts": kpis.pop("stockouts"),
        "line_stop_risks": kpis.pop("line_stop_risks"),
        "min_slack_s": kpis.pop("min_slack_s"),
        "amr_fleet": kpis.pop("amr_fleet"),
        "positions": summary.positions,
        "area_m2": summary.area_m2,
        **kpis,
        "params": {
            "jph": params.jph,
            "availability": params.availability,
            "amr_delay_s": params.amr_delay_s,
        },
    }


EXECUTORS = {
    "get_material_policy": get_material_policy,
    "simulate_scenario": simulate_scenario,
    "what_if": what_if,
}


def execute_tool(name: str, arguments: dict[str, Any], data: Dataset) -> dict[str, Any]:
    """Run one tool; bad names or arguments become an error result, never an exception."""
    executor = EXECUTORS.get(name)
    if executor is None:
        return {"error": f"Unknown tool '{name}'", "tools": list(EXECUTORS)}
    try:
        return executor(data, **arguments)
    except TypeError as exc:
        return {"error": f"Invalid arguments for {name}: {exc}"}
    except ValidationError as exc:
        problems = "; ".join(
            f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in exc.errors()
        )
        return {"error": f"Invalid parameter value – {problems}"}
    except (UnknownScenarioError, ValueError) as exc:
        return {"error": str(exc)}
    except Exception as exc:  # engine bug: let the model answer instead of HTTP 500
        logger.exception("Copilot tool %s(%s) failed", name, arguments)
        return {"error": f"{name} failed inside the engine ({type(exc).__name__})"}
