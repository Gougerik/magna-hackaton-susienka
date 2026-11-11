"""`/api` routes. Engine, simulation and copilot endpoints use the loaded dataset."""

from dataclasses import replace
from typing import Annotated
from xml.etree.ElementTree import ParseError
from zipfile import BadZipFile

from fastapi import APIRouter, Depends, HTTPException, Query, Request, UploadFile
from openpyxl.utils.exceptions import InvalidFileException

from app.ai.agent import run_chat
from app.ai.client import LlmClient, LlmError, LlmUnavailableError, OpenAiLlm
from app.data import Dataset, load_data
from app.domain.models import (
    ChatRequest,
    ChatResponse,
    ErrorDetail,
    LineSideSlot,
    MaterialPolicy,
    PlanSlot,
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
from app.scenarios import UnknownScenarioError, apply_scenario, load_scenarios
from app.settings import get_settings

router = APIRouter(prefix="/api")
Params = Annotated[ScenarioParams, Query()]


def get_dataset(request: Request) -> Dataset:
    """Dataset loaded at startup (lifespan); loaded on first use if startup was skipped."""
    if not hasattr(request.app.state, "dataset"):
        request.app.state.dataset = load_data()
    return request.app.state.dataset


ScenarioId = Annotated[
    str | None, Query(description="Predefined scenario applied before `params`")
]


def resolve(
    scenario_id: str | None, params: ScenarioParams, data: Dataset
) -> tuple[ScenarioParams, list[PlanSlot], Scenario | None]:
    """Scenario params first, then fields the client sent; mix change applied to the plan."""
    try:
        return apply_scenario(scenario_id, params, data.plan)
    except UnknownScenarioError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get("/materials", operation_id="listMaterials", tags=["engine"])
def list_materials(
    params: Params, request: Request, scenario_id: ScenarioId = None
) -> list[MaterialPolicy]:
    data = get_dataset(request)
    params, plan, _ = resolve(scenario_id, params, data)
    return pipeline.material_policies(plan, data.bom, data.materials, params)


@router.get("/supermarket", operation_id="getSupermarket", tags=["engine"])
def get_supermarket(
    params: Params, request: Request, scenario_id: ScenarioId = None
) -> SupermarketSummary:
    data = get_dataset(request)
    params, plan, _ = resolve(scenario_id, params, data)
    return pipeline.supermarket(plan, data.bom, data.materials, params)


@router.get("/line-side", operation_id="listLineSideSlots", tags=["engine"])
def list_line_side_slots(
    params: Params, request: Request, scenario_id: ScenarioId = None
) -> list[LineSideSlot]:
    data = get_dataset(request)
    params, plan, _ = resolve(scenario_id, params, data)
    return pipeline.line_side(plan, data.bom, params)


@router.post("/simulate", operation_id="simulate", tags=["simulation"])
def simulate(body: SimulateRequest, request: Request) -> SimulationResult:
    data = get_dataset(request)
    params, plan, scenario = resolve(body.scenario_id, body.params, data)
    try:
        return pipeline.simulation(
            plan,
            data.bom,
            data.materials,
            params,
            low_stock_materials=scenario.low_stock_materials if scenario else None,
            low_stock_ratio=scenario.low_stock_ratio if scenario else 1.0,
        )
    except ValueError as exc:  # e.g. the plan does not fit the shifts at this JPH
        raise HTTPException(status_code=422, detail=str(exc)) from exc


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


def get_llm() -> LlmClient:
    """Overridden with a fake client in tests (`app.dependency_overrides`)."""
    return OpenAiLlm(get_settings())


@router.post(
    "/chat",
    operation_id="chat",
    tags=["copilot"],
    responses={
        502: {"model": ErrorDetail, "description": "LLM answered with an error"},
        503: {
            "model": ErrorDetail,
            "description": "LLM unreachable or model missing – copilot offline",
        },
    },
)
def chat(
    body: ChatRequest,
    request: Request,
    llm: Annotated[LlmClient, Depends(get_llm)],
) -> ChatResponse:
    try:
        return run_chat(body, llm, get_dataset(request))
    except LlmUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except LlmError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
