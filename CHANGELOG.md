# Changelog

All notable changes, grouped by milestone release (`development → main`). Format based on [Keep a Changelog](https://keepachangelog.com/); commits follow Conventional Commits.

## [Unreleased]

## [Final – Mentor answers] – 2026-11-11

Mentor answers from the final morning applied. Checked on `development` @ f98f0f2: lint, typecheck, tests (BE 142, FE 68), build, all seven scenarios via API (request counts, stock-outs and risks unchanged).

### Changed
- Tier-2 hop defaults to 0 m: the mentors confirmed that their "200 m" is the AMR leg and the Line-2 SM sits at the line. A tier-2 move takes 60 s instead of 240 s, the 8-family changeover preparation 13 min instead of 61 min, the line trigger 1–2 instead of 1–7 pcs; Min/Max, 138 positions, 104 m² and 1 AMR unchanged (#49).
- Demo script: the 60 s "code" part is a live demo of the app (mentors: a working-app demo is enough) (#49).
- Light grey page background (`#f3f3f3`) so white cards stand out on a projector (#48).

### Documentation
- Mentor answers recorded in `decisions.md`: no σ_LT data (25 % assumption stays), one stack per floor position, tier-2 hop 0 m; findings 6 and 7 updated (lowest slack 6 min, preparation 13 min) (#49).

### Known limitations
- `qwen3:8b` can still misquote a number in the answer text; the engine calls under it are exact.
- Line rate and changeover time apply to the whole week (no per-day values).

## [Final – Demo] – 2026-11-11

Fixes from the M3 smoke test and the last assignment gap (changing conditions known in advance), plus the 3-minute presentation script. Checked on `development` @ 62fec6c: lint, typecheck, tests (BE 142, FE 68), build, all seven scenarios via API with the M3 values.

### Added
- Scenario *Longer changeover* (`long_changeover`, 30 instead of 20 min): 2 h more changeover time, staging in time, production ends only 10 min later – finding 9 (#41).
- Simulation, changeover and AMR pages use the parameters changed on the dashboard; untouched fields keep the scenario values (#43).
- CI builds the frontend on every PR (#42).
- Demo script for the 3-minute final presentation with a 4-slide outline (#44).

### Fixed
- Copilot answers use plant terms (štapeľ, rezerva, …) instead of field names such as `min_slack_s` (#39).
- Plan upload button no longer moves with a long file name (#40).

### Known limitations
- `qwen3:8b` can still misquote a number in the answer text; the engine calls under it are exact.
- Line rate and changeover time apply to the whole week (no per-day values).
- Tier-2 distance (200 m) still to be clarified with the mentors.

## [M3 – AI copilot] – 2026-11-11

The copilot answers what-if questions with the local `qwen3:8b` model and calls the calculation engine. Every number it shows comes from a tool result. The point-of-use trigger closes the last gap in the assignment flow. Constraints, risks, diagrams and manuals are final. Smoke test: [`docs/smoke-test-m3.md`](docs/smoke-test-m3.md).

### Added
- Copilot agent loop is back (revert of #22): Ollama via the `openai` client, at most 4 tool rounds, tools `get_material_policy`, `simulate_scenario`, `what_if`. Engine errors and ambiguous material names come back as tool results, never as a 500 (#25).
- Point-of-use trigger `MaterialPolicy.line_trigger`: pieces left at the line slot when the next stack is requested from the Line-2 SM. Shared tier-2 delivery time with the simulation, new dashboard column and assumption 22 (#34).
- Dashboard critical-materials KPI filled from the week simulation (#29).
- Demo script, demo plan workbook `docs/demo/demo-plan-mix.xlsx` and batch 3 plan (#26).
- Mermaid architecture diagrams and `docs/findings.md`, with a constraints and risks list (#30, #35).
- Nx agent skills and configs shared with the team; `pnpm dev` runs in the Nx terminal UI (#32).

### Changed
- qwen3 thinking switched off and copilot prompt tightened. "Why is X critical?" now simulates, and tool numbers are rounded for the model (#27, #28).
- User and system manuals finalised with screenshots (#33). Copilot examples limited to questions it can answer (#35).
- Backend no longer depends on pandas (#31).

### Fixed
- Scenario kept in the URL across the simulation, changeover and AMR pages; each scenario is simulated once (#29).
- AMR, changeover, upload, flow and chart views polished after the UI audit (#29).
- `POST /api/simulate` answers 422 instead of 500 for parameters the shift model cannot run (#31).
- Simulation charts tick the most critical materials by default, not the first three (#36).

### Known limitations
- `qwen3:8b` answer text can misquote numbers or use wrong terms; the engine calls under the answer are exact. First answer after a cold start takes ~20 s.
- One JPH and one changeover time for the whole week.
- An uploaded plan stays active until the next upload or a backend restart.
- Tier-2 distance (200 m) still to be clarified with the mentors.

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

