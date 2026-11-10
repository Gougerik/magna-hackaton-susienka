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
| Generated client | `libs/queries/` | orval → typed TanStack Query hooks (never hand-edited) |
| UI primitives | `libs/ui/` | bare shadcn/ui components, app-agnostic |
| Frontend | `apps/frontend/` | Vite + React SPA: dashboard, layout, simulation, AMR queue, changeover, copilot |

## Material flow model (two tiers)

```
Existing SM ──AMR (200 m, 4 km/h, 30 s load/unload, ≤ 2 stacks)──► Line-2 SM ──short hop (20 m)──► point of use
                                                                                 (11 family slots + changeover zone)
          ◄────────────────────────── empty stacks return ──────────────────────────
```

## Calculation pipeline

production plan → variant → material consumption → required stock → Min/Max → pieces per stack → number of stacks → supermarket size → replenishment trigger → changeover prep → AMR request → material exchange → delivery to point of use.

Formulas: [`decisions.md`](decisions.md) D18–D20 and AGENTS.md "Core formulas".

## API (planned contract – MAG-10)

| Method | Path | Returns |
|---|---|---|
| GET | `/health` | status, Ollama reachability |
| GET | `/api/materials` | `MaterialPolicy[]` – demand, LT, SS, Min, Max, stacks per material |
| GET | `/api/supermarket` | `SupermarketSummary` – positions, area, AMR fleet, layout positions |
| GET | `/api/line-side` | `LineSideSlot[]` – family slots, changeover zone |
| POST | `/api/simulate` | `SimulationResult` – time series, AMR requests, events |
| GET | `/api/scenarios` | predefined test scenarios |
| POST | `/api/plan/upload` | replaces in-memory plan from xlsx |
| POST | `/api/chat` | copilot answer + executed tool calls |

All calculation endpoints accept `ScenarioParams` overrides (JPH, availability, σ_LT ratio, AMR parameters).

## Data model (main entities)

`Variant(type, drive)` · `Material(id, family, pcs_per_stack)` · `BomLine(variant, family, material, qty)` · `PlanSlot(line, day, shift, seq, variant, qty)` · `LogisticsParams` · `MaterialPolicy` · `SupermarketPosition(x, y, kind, material)` · `LineSideSlot` · `AmrRequest(id, material, from, to, stacks, created, due, priority, status)` · `SimulationResult`.

Units inside the backend: seconds, pieces, metres.

## Cross-cutting

- Configuration: `.env` via pydantic-settings (`LLM_BASE_URL`, `LLM_MODEL`, `LLM_API_KEY`).
- Errors: global FastAPI exception handler; React error boundary + toast.
- i18n: `use-intl`, `messages/sk.json` + `en.json`.
- No database, no Docker, no auth (local demo) – see decisions D5, D14.
