"""API contract: pydantic models shared by api, engine, sim and ai layers.

Units: seconds, pieces, metres (convert only in the UI). Field names are snake_case and
become the JSON keys consumed by the orval-generated client in `libs/queries`.
"""

from typing import Any, Literal

from pydantic import BaseModel, Field, model_validator


class Variant(BaseModel):
    """A gearbox variant and its drive configuration from the production plan."""

    type: str = Field(min_length=1, description="Normalised variant type, e.g. '56 H2'")
    drive: str = Field(min_length=1, description="Drive configuration, e.g. 'FWD'")


class Material(BaseModel):
    """A material that can be stored in a line-side supermarket stack."""

    id: str = Field(
        min_length=1, description="Material identifier from the source workbook"
    )
    family: str = Field(min_length=1, description="Material family, e.g. 'IS2'")
    pcs_per_stack: int = Field(gt=0, description="Pieces in one full stack")
    current_stacks: int | None = Field(
        default=None,
        ge=0,
        description="Current stack count in the existing supermarket when provided",
    )


class BomLine(BaseModel):
    """One variant-to-material mapping from the converter workbook."""

    variant: Variant
    family: str = Field(min_length=1)
    material: str = Field(min_length=1, description="Material identifier")
    qty: int = Field(default=1, gt=0, description="Pieces consumed per gearbox")


class PlanSlot(BaseModel):
    """One scheduled production quantity for a variant in a line shift."""

    line: str = Field(min_length=1)
    day: Literal[
        "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"
    ]
    shift: Literal["D", "N", "D+N"]
    seq: int = Field(gt=0, description="Production order within the day")
    variant: Variant
    packaging: str = Field(min_length=1)
    qty: int = Field(gt=0, description="Planned gearboxes")


class ScenarioParams(BaseModel):
    """Logistics parameters; defaults = assignment values (D18–D20), every field overridable."""

    jph: float = Field(55, gt=0, description="Line rate, jobs (gearboxes) per hour")
    availability: float = Field(
        0.995, gt=0.5, lt=1, description="Required material availability"
    )
    sigma_lt_ratio: float = Field(
        0.25, ge=0, description="Std dev of lead time as share of mean"
    )
    amr_speed_mps: float = Field(
        4 / 3.6, gt=0, description="AMR speed, metres per second"
    )
    amr_load_s: float = Field(30, ge=0, description="AMR loading time per trip")
    amr_unload_s: float = Field(30, ge=0, description="AMR unloading time per trip")
    amr_capacity_stacks: int = Field(2, ge=1, description="Stacks carried per AMR trip")
    amr_distance_m: float = Field(
        200, gt=0, description="Existing SM to Line-2 SM, one way"
    )
    tier2_distance_m: float = Field(
        0,
        ge=0,
        description="Line-2 SM to point of use, one way (mentors: SM at the line)",
    )
    tier2_fleet: int = Field(
        1, ge=1, description="Vehicles for tier-2 moves Line-2 SM ↔ line (changeovers)"
    )
    amr_utilisation: float = Field(
        0.85, gt=0, le=1, description="Planned AMR utilisation"
    )
    amr_delay_s: float = Field(
        0, ge=0, description="Extra delay added to every AMR trip"
    )
    changeover_s: float = Field(20 * 60, ge=0, description="Changeover duration")
    shift_s: float = Field(12 * 3600, gt=0, description="Shift length incl. break")
    break_s: float = Field(30 * 60, ge=0, description="Break per shift, mid-shift")
    day_shift_start_s: float = Field(
        6 * 3600, ge=0, lt=12 * 3600, description="Day shift start after midnight"
    )
    changeover_reserve_s: float = Field(
        5 * 60, ge=0, description="Reserve within the changeover window"
    )
    line_slot_stacks: int = Field(
        1, ge=1, description="Stacks held at one point-of-use slot on the line"
    )
    basket_width_m: float = Field(0.630, gt=0, description="Basket outer width")
    basket_depth_m: float = Field(0.430, gt=0, description="Basket outer depth")
    basket_height_m: float = Field(0.135, gt=0, description="Basket outer height")

    @model_validator(mode="after")
    def _shifts_fit_the_day(self) -> "ScenarioParams":
        """Day + night shift must fit in 24 h and keep productive time after the break."""
        if self.break_s >= self.shift_s:
            raise ValueError("break_s must be shorter than shift_s")
        if 2 * self.shift_s > 24 * 3600:
            raise ValueError("two shifts (shift_s) must fit in 24 hours")
        return self


class MaterialPolicy(BaseModel):
    """Stock policy of one material in the Line-2 supermarket (mandatory calculations 1–4)."""

    id: str = Field(description="Material, e.g. 'IS2 (2_56)'")
    family: str = Field(description="Material family, e.g. 'IS2'")
    demand_per_h: float = Field(description="Average consumption, pieces per hour")
    lead_time_s: float = Field(
        description="Replenishment lead time (AMR loop incl. handling)"
    )
    lead_time_demand: float = Field(description="Pieces consumed during the lead time")
    safety_stock: float = Field(description="z × σ_LT × d, pieces")
    min: int = Field(description="Reorder trigger, pieces (rounded up to full stacks)")
    max: int = Field(
        description="Stock after replenishment, pieces (rounded up to full stacks)"
    )
    pcs_per_stack: int
    stacks_full: int = Field(description="Full stacks needed at Max")
    stacks_empty: int = Field(description="Positions for returning empty stacks")
    line_trigger: int = Field(
        description="Pieces left at the point of use when the next stack is requested "
        "from the Line-2 SM (tier-2 replenishment trigger)"
    )


class SupermarketPosition(BaseModel):
    """One floor position of the generated Line-2 supermarket layout."""

    x: float = Field(description="Left edge, metres from layout origin")
    y: float = Field(description="Top edge, metres from layout origin")
    width: float
    depth: float
    kind: Literal["full", "empty", "changeover"]
    material: str | None = None


class SupermarketSummary(BaseModel):
    """Supermarket size, AMR fleet and layout (mandatory calculation 5)."""

    positions: int
    area_m2: float
    width_m: float
    depth_m: float
    amr_fleet: int
    amr_trips_per_h: float
    amr_cycle_s: float
    layout: list[SupermarketPosition]


class LineSideSlot(BaseModel):
    """Point-of-use slot at the line (mandatory calculation 7)."""

    id: str
    kind: Literal["family", "changeover"]
    family: str | None = Field(
        default=None, description="None for the shared changeover zone"
    )
    material: str | None = Field(
        default=None, description="Material of the running variant"
    )
    next_material: str | None = Field(
        default=None, description="Material prepared for next variant"
    )
    variant: str | None = Field(
        default=None, description="Running gearbox variant type, e.g. '56 N2'"
    )
    next_variant: str | None = Field(
        default=None, description="Variant prepared by the next changeover"
    )
    stacks: int
    distance_m: float


class AmrRequest(BaseModel):
    """Transport request for an AMR (mandatory calculations 6, 8, 9)."""

    id: str
    material: str
    source: str
    destination: str
    stacks: int
    reason: Literal["replenishment", "changeover", "empty_return"]
    created_s: float = Field(description="Seconds from week start")
    due_s: float = Field(description="Latest delivery time before stock-out")
    slack_s: float = Field(
        description="time_to_stockout − lead time; < 0 = line-stop risk"
    )
    priority: int = Field(description="1 = most urgent")
    status: Literal["open", "in_transit", "delivered"] = Field(
        description="Status at the end of the horizon"
    )
    dispatched_s: float | None = Field(
        default=None, description="AMR picked the request up"
    )
    delivered_s: float | None = Field(
        default=None, description="Material arrived at the destination"
    )
    changeover_id: str | None = Field(
        default=None, description="Changeover window this request prepares or clears"
    )


class MaterialSeries(BaseModel):
    material: str
    family: str
    min: int = Field(description="Reorder trigger, pieces (chart reference line)")
    max: int = Field(description="Stock after replenishment, pieces")
    stock: list[float] = Field(description="Pieces at each `t_s` sample")
    time_to_stockout_s: list[float] = Field(
        description="Capped at the simulation horizon"
    )


class SimEvent(BaseModel):
    t_s: float
    kind: Literal[
        "changeover_prep",
        "changeover_start",
        "changeover_end",
        "request_created",
        "request_dispatched",
        "delivery",
        "stockout",
        "shift_start",
        "shift_end",
    ]
    material: str | None = None
    variant: str | None = None
    message: str


class SimKpis(BaseModel):
    stockouts: int
    stockout_s: float = Field(description="Total line-stop time caused by stock-outs")
    requests_total: int
    line_stop_risks: int = Field(description="Requests created with slack_s < 0")
    min_slack_s: float
    max_open_requests: int
    amr_fleet: int
    amr_utilisation: float


class TimelineSlot(BaseModel):
    """Production or changeover block of the line (Gantt rows)."""

    start_s: float
    end_s: float
    kind: Literal["production", "changeover"]
    variant: str = Field(description="Variant produced, or the target of a changeover")
    qty: float = Field(description="Gearboxes built, 0 for changeover")


class ChangeoverWindow(BaseModel):
    """Changeover between two variants (mandatory calculation 8)."""

    id: str
    from_variant: str
    to_variant: str
    prep_start_s: float = Field(
        description="Staging starts: start − reserve − ceil(families / AMRs) × tier-2 cycle"
    )
    start_s: float
    end_s: float
    changed_families: list[str] = Field(
        description="Families whose material changes; staged in the changeover zone"
    )
    request_ids: list[str] = Field(
        description="AMR requests delivering new / removing old material"
    )


class SimulateRequest(BaseModel):
    scenario_id: str | None = Field(
        default=None, description="Predefined scenario to start from"
    )
    params: ScenarioParams = Field(default_factory=ScenarioParams)


class SimulationResult(BaseModel):
    """Precomputed week (fixed 60 s step, D4); series downsampled to `sample_s`."""

    params: ScenarioParams
    horizon_s: float
    sample_s: float
    t_s: list[float]
    series: list[MaterialSeries]
    events: list[SimEvent]
    requests: list[AmrRequest]
    timeline: list[TimelineSlot]
    changeovers: list[ChangeoverWindow]
    kpis: SimKpis


class Scenario(BaseModel):
    """One of the mandatory test scenarios; UI translates by `id`."""

    id: str
    name: str
    description: str
    params: ScenarioParams
    mix_from_variant: str | None = Field(
        default=None, description="Mix change: variant type that loses volume"
    )
    mix_to_variant: str | None = Field(
        default=None, description="Mix change: variant type that gains the volume"
    )
    mix_share: float = Field(
        default=0, ge=0, le=1, description="Share of `mix_from_variant` volume moved"
    )
    low_stock_materials: list[str] = Field(
        default_factory=list,
        description="Below trigger: materials found below Min when the line first uses them",
    )
    low_stock_ratio: float = Field(
        default=1,
        ge=0,
        le=1,
        description="Stock of each `low_stock_materials` entry as a share of Min",
    )


class PlanUploadResult(BaseModel):
    filename: str
    variants: list[str]
    slots: int
    total_qty: int
    warnings: list[str]


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class ChatRequest(BaseModel):
    message: str = Field(min_length=1)
    history: list[ChatMessage] = Field(default_factory=list)
    locale: Literal["sk", "en"] = Field(
        default="en", description="UI language the copilot answers in (D7a)"
    )


class ToolCallRecord(BaseModel):
    """Engine tool the copilot executed; UI renders numbers from `result`, not from text."""

    name: str
    arguments: dict[str, Any]
    result: dict[str, Any]


class ChatResponse(BaseModel):
    answer: str
    tool_calls: list[ToolCallRecord]


class ErrorDetail(BaseModel):
    """Body of an HTTP error raised by the API (FastAPI `HTTPException`)."""

    detail: str
