# Changelog

All notable changes, grouped by milestone release (`development → main`). Format based on [Keep a Changelog](https://keepachangelog.com/); commits follow Conventional Commits.

## [Unreleased]

## [M2 – Simulation & AMR] – 2026-11-11

Full MVP: the week is simulated in 60 s steps with AMR requests, slack priority and changeover staging; the six mandatory scenarios run end to end and are visible in the UI. Calculations 6, 8 and 9 are now covered. Smoke test: [`docs/smoke-test-m2.md`](docs/smoke-test-m2.md).

### Added
- Simulation contract frozen: timeline slots, changeover windows, requests with dispatch / delivery times, KPIs (#14).
- Week simulation: request at stock position ≤ Min (one AMR batch), minimum AMR fleet from the engine, time-to-stock-out from planned consumption, stock-out time, low stock injected at first use (#15).
- AMR dispatch by lowest current slack; priority = rank in the open queue at creation (#15).
- Mix change scenario shifts variant volume in the plan; finding: only the set of variants changes the stack count (#15, assumption 17).
- Changeover staging: per changed family one stack to the changeover zone before the start and the old one back after, own tier-2 vehicles, prep time scales with families / vehicles (#15).
- Six mandatory scenarios in `data/scenarios.json` with end-to-end tests; `scenario_id` on simulate, materials, supermarket and line-side (#15, #16).
- Copilot chat page with tool-call details and offline message, on the stub endpoint (#17).
- Simulation, changeover and AMR views: timeline with play, stock charts, time-to-stock-out list, day timeline with before / during / after, AMR queue, scenario select, render tests (#19).

### Changed
- Compact supermarket layout: one two-row block per material family, AMR aisles between lanes – standard plan 104 m² instead of 255 m² (#18).
- Simulation runtime test bound relaxed for shared CI runners (#20).

### Known limitations
- Copilot answers come from the stub; the agent loop (MAG-51) was merged early and reverted (#22), it returns in M3.
- Tier-2 distance (200 m) still to be clarified with the mentors.

## [M1 – Core calculations] – 2026-11-10

All nine mandatory calculations except the time-based ones (6, 8, 9 come with the simulation in M2) run on the bundled Line 2 data and are visible in the UI. Smoke test: [`docs/smoke-test-m1.md`](docs/smoke-test-m1.md).

### Added
- Nx + pnpm monorepo with pinned toolchain (Node 24, Python 3.12 via uv), no Docker (#3).
- FastAPI backend: `/health` with Ollama probe, API contract with explicit operation ids, six mandatory test scenarios (#3).
- GitHub Actions `ci` (lint, typecheck, tests, engine coverage ≥ 80 %, OpenAPI freshness), required on `development` and `main` (#3).
- Vite + React frontend, navia ESLint/Prettier rules, husky + commitlint, orval-generated TanStack Query client (#4).
- `libs/ui` (bare shadcn), SK/EN i18n with `use-intl`, app shell with routing, error page and API toasts (#5).
- Calculation engine (#6, #10): AMR lead time (420 s loop), consumption over time from the production mix (shifts, breaks, 20 min changeovers), safety stock (z for 99.5 %), Min/Max rounded to full stacks, full/empty stacks, supermarket size and layout, minimum AMR fleet, 13 line-side family slots and changeover zone size.
- Importers (#10): Line 2 weekly plan (Tue–Sun, `Carton NEW` / `Inv. D3.6` excluded), variant converter incl. `G1` / `G2/Rev`, stack capacities → committed CSV; xlsx plan upload.
- `/api/materials`, `/api/supermarket`, `/api/line-side` return engine results over real data (#10).
- Dashboard: Min/Max table, KPI cards, parameter panel with recalculation; SVG supermarket layout and material flow view (#9).
- Golden values computed by hand in Excel and asserted by engine and API tests (MAG-20).
- Mentor answers recorded in `docs/decisions.md` and the Slovak summary (#7); verified commands, `CLAUDE.md` → `AGENTS.md` (#8).

### Changed
- `LogisticsParams` merged into `ScenarioParams` – one parameter set for API, engine and simulation (#10).
- Tier-2 distance default 20 m → 200 m (mentor answer, still to clarify) (#7, #10).

### Known limitations
- Simulation, AMR request queue, changeover timeline and copilot are stubs (batch 2).
- Supermarket layout is one row per material.

## Planned releases

- **M3 – AI copilot** (~h17)
