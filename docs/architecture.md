# Architecture

Intelligent Logistic Supermarket – team 9. Why each choice was made: [`decisions.md`](decisions.md). This file describes **what** the system looks like; keep it in sync when API, data model or components change.

## Overview

```mermaid
flowchart LR
  subgraph inputs["Assignment inputs (read-only)"]
    xlsx["Weekly plan, converter,<br/>stored materials (.xlsx)"]
  end
  subgraph backend["apps/backend – FastAPI, Python 3.12"]
    importers["importers/<br/>normalise + log data issues"]
    data[("data/*.csv<br/>scenarios.json")]
    engine["engine/<br/>pure calculations"]
    sim["sim/<br/>week, 60 s step"]
    ai["ai/<br/>agent loop + 3 tools"]
    api["api/<br/>REST, openapi.json"]
  end
  ollama["Ollama qwen3:8b<br/>(local, native)"]
  subgraph frontend["apps/frontend – React + Vite"]
    queries["libs/queries<br/>orval hooks"]
    pages["pages: dashboard, layout,<br/>simulation, changeover, AMR, copilot"]
  end

  xlsx --> importers --> data --> engine
  engine --> sim
  api --> engine & sim & ai
  ai -- tool calls --> engine & sim
  ai <-- OpenAI API --> ollama
  pages --> queries -- "HTTP /api (Vite proxy)" --> api
  pages -. "upload .xlsx" .-> api -.-> importers
```

| Component | Location | Responsibility |
|---|---|---|
| Importers | `apps/backend/app/importers/` | Read provided xlsx (plan, converter, stack capacities), normalise names, write CSV |
| Data | `apps/backend/data/` | Committed normalised CSV + scenario JSON (no database) |
| Domain | `apps/backend/app/domain/` | Pydantic models shared by all backend layers |
| Engine | `apps/backend/app/engine/` | Pure, deterministic calculations (consumption, Min/Max, stacks, area, AMR fleet, line-side) |
| Simulation | `apps/backend/app/sim/` | Fixed-step week simulation: consumption, triggers, AMR queue, changeovers |
| AI | `apps/backend/app/ai/` | Copilot agent loop: LLM chooses engine tools, backend executes, LLM explains |
| API | `apps/backend/app/api/` | FastAPI routers, explicit `operation_id`, exports `openapi.json` |
| Generated client | `libs/queries/` | orval → typed TanStack Query hooks in `src/` (never hand-edited); hand-written `custom-instance.ts` does the `fetch`, returns the parsed body and throws `ApiError(status, body)` on non-2xx |
| UI primitives | `libs/ui/` | bare shadcn/ui components, app-agnostic |
| Frontend | `apps/frontend/` | Vite + React SPA: dashboard, layout, simulation, AMR queue, changeover, copilot |

## Material flow model (two tiers)

```
Existing SM ──AMR (200 m, 4 km/h, 30 s load/unload, ≤ 2 stacks)──► Line-2 SM ─tier-2 hop (200 m)─► point of use
                                                                                 (13 family slots + changeover zone)
          ◄────────────────────────── empty stacks return ──────────────────────────
```

## Calculation pipeline

production plan → variant → material consumption → required stock → Min/Max → pieces per stack → number of stacks → supermarket size → replenishment trigger → changeover prep → AMR request → material exchange → delivery to point of use.

Formulas: [`decisions.md`](decisions.md) D18–D20 and AGENTS.md "Core formulas".

## Copilot question (sequence)

The model only chooses tools and words; every number comes from the engine (D8). The UI shows the tool results under the answer.

```mermaid
sequenceDiagram
  actor User
  participant UI as Copilot page
  participant API as POST /api/chat
  participant Agent as ai/agent.run_chat
  participant LLM as Ollama qwen3:8b
  participant Tools as ai/tools → engine / sim

  User->>UI: "Prečo je G4 kritický?"
  UI->>API: {message, history, locale}
  API->>Agent: ChatRequest
  Agent->>LLM: system prompt + history + tools
  loop at most 4 tool rounds
    LLM-->>Agent: tool_calls (e.g. get_material_policy, simulate_scenario)
    Agent->>Tools: execute (same call in one question runs once)
    Tools-->>Agent: engine result (errors become a result, never a 500)
    Agent->>LLM: tool results (floats rounded for the model)
  end
  LLM-->>Agent: answer text
  Agent-->>API: answer + tool_calls with exact results
  API-->>UI: ChatResponse (503 if Ollama is down)
  UI-->>User: answer + expandable "engine calls"
```

## AMR request lifecycle

Created by the simulation (`app/sim/simulation.py`, assumptions 14, 16, 18 in `decisions.md`).

```mermaid
stateDiagram-v2
  [*] --> open: replenishment – stock position reaches Min
  [*] --> open: changeover – prep start (stage new material)
  [*] --> open: empty_return – changeover end (take old stack back)
  open --> in_transit: free vehicle takes the request with the lowest current slack (ties – oldest)
  in_transit --> delivered: load + drive + unload (+ AMR delay)
  delivered --> [*]

  note right of open
    slack = time to stock-out − lead time
    slack < 0 → line-stop risk (red)
    priority = rank in the open queue when raised
  end note
```

Replenishment rides the AMR loop (existing SM → Line-2 SM); changeover and empty-return moves are tier-2 moves with their own vehicles (D17), so changeovers never take AMRs off the loop.

## API contract (MAG-10)

Models: `apps/backend/app/domain/models.py`. Schema: `apps/backend/openapi.json` (regenerate with `pnpm definitions`). Engine endpoints run `app/engine/pipeline.py` over the dataset loaded from `apps/backend/data/*.csv` (replaced by `POST /api/plan/upload`). Endpoints marked *stub* return fake data from `app/api/stub_data.py` until batch 2.

| Method | Path | operationId | Returns |
|---|---|---|---|
| GET | `/health` | `getHealth` | `Health` – status, Ollama reachability |
| GET | `/api/materials` | `listMaterials` | `MaterialPolicy[]` – demand, LT, LT demand, SS, Min, Max, stacks full/empty for every material the plan consumes |
| GET | `/api/supermarket` | `getSupermarket` | `SupermarketSummary` – positions, area, AMR fleet, layout positions incl. changeover staging |
| GET | `/api/line-side` | `listLineSideSlots` | `LineSideSlot[]` – 13 family slots + changeover zone at plan start (first variant running, second prepared) |
| POST | `/api/simulate` | `simulate` | `SimulationResult` – sampled stock / time-to-stockout series (with Min/Max), events, AMR requests, production + changeover timeline, changeover windows, KPIs – fixed 60 s step simulation (`app/sim/simulation.py`), sampled every 15 min |
| GET | `/api/scenarios` | `listScenarios` | `Scenario[]` – six mandatory test scenarios from `data/scenarios.json` (params + optional mix shift and low start stock) |
| POST | `/api/plan/upload` | `uploadPlan` | `PlanUploadResult` – multipart `file` (.xlsx only), imported variants, counts and warnings |
| POST | `/api/chat` | `chat` | `ChatResponse` – answer + executed tool calls (name, arguments, engine result). Body `{message, history, locale: sk\|en}`; agent loop in `app/ai/` (≤ 4 tool rounds, tools `get_material_policy`, `simulate_scenario`, `what_if`); **503** when the LLM is unreachable or the model is missing, 502 on other LLM errors |

GET calculation endpoints take every `ScenarioParams` field as an optional query parameter (defaults = assignment values) plus optional `scenario_id` (scenario params and mix change applied first, explicit query fields override). `POST /api/simulate` takes `{scenario_id?, params}`: scenario params first, then fields the client explicitly sent override them.

## Data model (main entities)

`Variant(type, drive)` · `Material(id, family, pcs_per_stack)` · `BomLine(variant, family, material, qty)` · `PlanSlot(line, day, shift, seq, variant, qty)` · `ScenarioParams` · `MaterialPolicy` · `SupermarketPosition(x, y, kind, material)` · `LineSideSlot` · `AmrRequest(id, material, source, destination, stacks, reason, created_s, due_s, slack_s, priority, status, dispatched_s, delivered_s, changeover_id)` · `TimelineSlot(start_s, end_s, kind, variant, qty)` · `ChangeoverWindow(id, from_variant, to_variant, prep_start_s, start_s, end_s, changed_families, request_ids)` · `Scenario(id, params, mix_from_variant, mix_to_variant, mix_share, low_stock_materials, low_stock_ratio)` · `SimulationResult`.

```mermaid
erDiagram
  PlanSlot }o--|| Variant : produces
  Variant ||--o{ BomLine : "consumes (converter)"
  BomLine }o--|| Material : "1 piece of"
  Material ||--|| MaterialPolicy : "sized as (Min/Max, stacks)"
  MaterialPolicy ||--o{ SupermarketPosition : "full + empty stacks"
  Material ||--o{ AmrRequest : "moved by"
  ChangeoverWindow ||--o{ AmrRequest : "stages / clears"
  Scenario ||--|| ScenarioParams : uses
  SimulationResult ||--o{ AmrRequest : contains
  SimulationResult ||--o{ ChangeoverWindow : contains
  SimulationResult ||--o{ MaterialSeries : contains

  PlanSlot {
    string day
    string shift
    int seq
    int qty
  }
  Variant {
    string type
    string drive
  }
  BomLine {
    string family
    string material
    int qty
  }
  Material {
    string id
    string family
    int pcs_per_stack
  }
  MaterialPolicy {
    float demand_per_h
    float lead_time_s
    float safety_stock
    int min
    int max
    int stacks_full
    int stacks_empty
  }
  AmrRequest {
    string id
    string reason
    float created_s
    float slack_s
    int priority
    string status
  }
  ChangeoverWindow {
    string id
    string from_variant
    string to_variant
    float prep_start_s
    float start_s
    float end_s
  }
```

Units inside the backend: seconds, pieces, metres.

The converter export `variant_materials.csv` has one row per variant type and mapped family (`variant, family, material, qty`), including the mentor-confirmed mappings for `G1` and `G2/Rev`. Drive is only available in the plan. The storage export `materials.csv` provides the corresponding stack capacity and current count (`material, family, pcs_per_stack, current_stacks`).

`app.data.load_data()` loads the three CSV files into a `Dataset` (`plan`, `bom`, `materials`) at startup. Calculation routes can read the active dataset from `request.app.state.dataset`. A successful upload replaces the active plan in memory for the current backend run and keeps the bundled converter and materials.

## Cross-cutting

- Configuration: `.env` via pydantic-settings (`LLM_BASE_URL`, `LLM_MODEL`, `LLM_API_KEY`).
- Errors: global FastAPI exception handler; React error boundary + toast.
- i18n: `use-intl`, `messages/sk.json` + `en.json`.
- No database, no Docker, no auth (local demo) – see decisions D5, D14.
