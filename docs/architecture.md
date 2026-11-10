# Architecture

Intelligent Logistic Supermarket – team 9. Why each choice was made: [`decisions.md`](decisions.md). This file describes **what** the system looks like; keep it in sync when API, data model or components change.

## Overview

```
 xlsx inputs ──► importers ──► data/*.csv ──► engine (pure functions) ──► sim (week, 60 s step)
                                                 ▲            │
                                     ai/ agent loop (tools)   ▼
                                        ▲    │            FastAPI REST ──openapi.json──► orval ──► libs/queries
                        Ollama qwen3:8b ┘    └─────────────────┘                                   │
                        (local, native)                                                  React + Vite frontend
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

Units inside the backend: seconds, pieces, metres.

The converter export `variant_materials.csv` has one row per variant type and mapped family (`variant, family, material, qty`), including the mentor-confirmed mappings for `G1` and `G2/Rev`. Drive is only available in the plan. The storage export `materials.csv` provides the corresponding stack capacity and current count (`material, family, pcs_per_stack, current_stacks`).

`app.data.load_data()` loads the three CSV files into a `Dataset` (`plan`, `bom`, `materials`) at startup. Calculation routes can read the active dataset from `request.app.state.dataset`. A successful upload replaces the active plan in memory for the current backend run and keeps the bundled converter and materials.

## Cross-cutting

- Configuration: `.env` via pydantic-settings (`LLM_BASE_URL`, `LLM_MODEL`, `LLM_API_KEY`).
- Errors: global FastAPI exception handler; React error boundary + toast.
- i18n: `use-intl`, `messages/sk.json` + `en.json`.
- No database, no Docker, no auth (local demo) – see decisions D5, D14.
