"""`/api` routes. Engine and simulation endpoints use the loaded dataset; chat is a stub."""

import json
from dataclasses import replace
from functools import lru_cache
from typing import Annotated
from xml.etree.ElementTree import ParseError
from zipfile import BadZipFile

from fastapi import APIRouter, HTTPException, Query, Request, UploadFile
from openpyxl.utils.exceptions import InvalidFileException

from app.api import stub_data
from app.data import DATA_DIR, Dataset, load_data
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
from app.engine import pipeline
from app.engine.consumption import unmapped_variants
from app.importers.plan import parse_plan

SCENARIOS_FILE = DATA_DIR / "scenarios.json"

router = APIRouter(prefix="/api")
Params = Annotated[ScenarioParams, Query()]


def get_dataset(request: Request) -> Dataset:
    """Dataset loaded at startup (lifespan); loaded on first use if startup was skipped."""
    if not hasattr(request.app.state, "dataset"):
        request.app.state.dataset = load_data()
    return request.app.state.dataset


@lru_cache
def load_scenarios() -> list[Scenario]:
    return [Scenario.model_validate(s) for s in json.loads(SCENARIOS_FILE.read_text())]


@router.get("/materials", operation_id="listMaterials", tags=["engine"])
def list_materials(params: Params, request: Request) -> list[MaterialPolicy]:
    data = get_dataset(request)
    return pipeline.material_policies(data.plan, data.bom, data.materials, params)


@router.get("/supermarket", operation_id="getSupermarket", tags=["engine"])
def get_supermarket(params: Params, request: Request) -> SupermarketSummary:
    data = get_dataset(request)
    return pipeline.supermarket(data.plan, data.bom, data.materials, params)


@router.get("/line-side", operation_id="listLineSideSlots", tags=["engine"])
def list_line_side_slots(params: Params, request: Request) -> list[LineSideSlot]:
    data = get_dataset(request)
    return pipeline.line_side(data.plan, data.bom, params)


@router.post("/simulate", operation_id="simulate", tags=["simulation"])
def simulate(body: SimulateRequest, request: Request) -> SimulationResult:
    params, scenario = body.params, None
    if body.scenario_id is not None:
        scenario = next((s for s in load_scenarios() if s.id == body.scenario_id), None)
        if scenario is None:
            raise HTTPException(
                status_code=404, detail=f"Unknown scenario '{body.scenario_id}'"
            )
        params = scenario.params.model_copy(
            update=body.params.model_dump(exclude_unset=True)
        )
    data = get_dataset(request)
    return pipeline.simulation(
        data.plan,
        data.bom,
        data.materials,
        params,
        low_stock_material=scenario.low_stock_material if scenario else None,
        low_stock_ratio=scenario.low_stock_ratio if scenario else 1.0,
    )


@router.get("/scenarios", operation_id="listScenarios", tags=["simulation"])
def list_scenarios() -> list[Scenario]:
    return load_scenarios()


@router.post("/plan/upload", operation_id="uploadPlan", tags=["plan"])
def upload_plan(file: UploadFile, request: Request) -> PlanUploadResult:
    filename = file.filename or ""
    if not filename.lower().endswith(".xlsx"):
        raise HTTPException(
            status_code=400, detail="Only .xlsx production plans are supported"
        )
    warnings: list[str] = []
    try:
        plan = parse_plan(file.file, warnings=warnings)
    except (
        BadZipFile,
        InvalidFileException,
        KeyError,
        OSError,
        ParseError,
        ValueError,
    ) as exc:
        raise HTTPException(
            status_code=400, detail=f"Invalid production plan: {exc}"
        ) from exc
    if not plan:
        raise HTTPException(status_code=400, detail="No Line 2 production slots found")

    dataset = get_dataset(request)
    warnings.extend(
        f"No converter mapping for {variant}"
        for variant in unmapped_variants(plan, dataset.bom)
    )
    request.app.state.dataset = replace(dataset, plan=plan)
    return PlanUploadResult(
        filename=filename,
        variants=sorted({slot.variant.type for slot in plan}),
        slots=len(plan),
        total_qty=sum(slot.qty for slot in plan),
        warnings=warnings,
    )


@router.post("/chat", operation_id="chat", tags=["copilot"])
def chat(body: ChatRequest) -> ChatResponse:
    return stub_data.chat(body.message)
