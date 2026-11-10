"""`/api` routes. Stubbed until the engine (MAG-28) and simulation (batch 2) are wired in."""

import json
from functools import lru_cache
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, UploadFile

from app.api import stub_data
from app.domain.models import (
    ChatRequest,
    ChatResponse,
    LineSideSlot,
    MaterialPolicy,
    PlanUploadResult,
    Scenario,
    ScenarioParams,
    SimulateRequest,
    SimulationResult,
    SupermarketSummary,
)

SCENARIOS_FILE = Path(__file__).resolve().parents[2] / "data" / "scenarios.json"

router = APIRouter(prefix="/api")
Params = Annotated[ScenarioParams, Query()]


@lru_cache
def load_scenarios() -> list[Scenario]:
    return [Scenario.model_validate(s) for s in json.loads(SCENARIOS_FILE.read_text())]


@router.get("/materials", operation_id="listMaterials", tags=["engine"])
def list_materials(params: Params) -> list[MaterialPolicy]:
    return stub_data.MATERIALS


@router.get("/supermarket", operation_id="getSupermarket", tags=["engine"])
def get_supermarket(params: Params) -> SupermarketSummary:
    return stub_data.supermarket()


@router.get("/line-side", operation_id="listLineSideSlots", tags=["engine"])
def list_line_side_slots(params: Params) -> list[LineSideSlot]:
    return stub_data.LINE_SIDE


@router.post("/simulate", operation_id="simulate", tags=["simulation"])
def simulate(body: SimulateRequest) -> SimulationResult:
    params = body.params
    if body.scenario_id is not None:
        scenario = next((s for s in load_scenarios() if s.id == body.scenario_id), None)
        if scenario is None:
            raise HTTPException(
                status_code=404, detail=f"Unknown scenario '{body.scenario_id}'"
            )
        params = scenario.params.model_copy(
            update=body.params.model_dump(exclude_unset=True)
        )
    return stub_data.simulation(params)


@router.get("/scenarios", operation_id="listScenarios", tags=["simulation"])
def list_scenarios() -> list[Scenario]:
    return load_scenarios()


@router.post("/plan/upload", operation_id="uploadPlan", tags=["plan"])
def upload_plan(file: UploadFile) -> PlanUploadResult:
    if not (file.filename or "").lower().endswith(".xlsx"):
        raise HTTPException(
            status_code=400, detail="Only .xlsx production plans are supported"
        )
    return PlanUploadResult(
        filename=file.filename or "",
        variants=["56 H2", "34M2", "56 N2"],
        slots=21,
        total_qty=6930,
        warnings=["(stub) plan not parsed yet"],
    )


@router.post("/chat", operation_id="chat", tags=["copilot"])
def chat(body: ChatRequest) -> ChatResponse:
    return stub_data.chat(body.message)
