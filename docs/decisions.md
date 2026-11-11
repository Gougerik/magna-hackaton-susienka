# Architecture & Technology Decisions

Project: Intelligent Logistic Supermarket – Magna hackathon, team 9
Status: **draft for team review** · Last update: 2026-11-10

Constraints that drive every decision:

- **Time:** ~20 h until submission, minus ≥ 4 h sleep ⇒ ~16 working hours.
- **Team:** 4 people – 2 frontend, 2 backend – working in parallel on feature branches.
- **Evaluation:** correctness of calculations, data logic, practical feasibility of the supermarket; hackathon theme is **AI integration**.
- **Cost:** no paid subscriptions or API keys.
- **Principle:** simplest option that satisfies the assignment. Nice-to-haves go to "Stretch goals".

Each decision lists: decision · alternatives considered · why · how it was verified · risk & mitigation.

---

## D1 – Monorepo: Nx + pnpm, Python via `nx:run-commands` + uv

- **Decision:** One Nx workspace (pattern from our earlier project *navia*): `apps/frontend`, `apps/backend`, `libs/queries` (generated API client), `libs/ui` (shared UI primitives). The Python app is managed by `uv`; its `project.json` defines `dev`, `test`, `lint`, `format`, `openapi` targets with the built-in `nx:run-commands` executor calling `uv run …`.
- **Alternatives:** `@nxlv/python` plugin; two separate folders with independent tooling; Turborepo.
- **Why:** one command for `dev`, `test`, `lint` across both stacks (`pnpm nx run-many`), `nx affected` in CI, and a layout the team already knows. `run-commands` needs no plugin – ~10 min setup, zero plugin risk.
- **Verified:** `@nxlv/python` README (v23) supports uv, but brings generators/inference we don't need and setup risk; `nx:run-commands` is part of core Nx.
- **Risk:** no Python dependency graph in Nx – irrelevant with a single Python project.

## D2 – Backend: Python 3.12 + FastAPI + pydantic v2

- **Decision:** FastAPI app in `apps/backend`, typed request/response models with pydantic, Excel import with openpyxl. pandas was planned but dropped: the stdlib `csv` module and plain Python cover the few hundred rows.
- **Alternatives:** Rust/Axum (as in navia), Node/NestJS.
- **Why:** calculations and Excel parsing are the core – Python is the fastest way to write and read them; FastAPI produces OpenAPI automatically (needed for D6). Rust would cost too much time for a 16 h build.
- **Verified:** uv docs have an official FastAPI integration guide (`uv run fastapi dev`).
- **Risk:** low.

## D3 – Calculation engine as pure functions inside the backend

- **Decision:** `apps/backend/app/engine/` – deterministic, side-effect-free functions with typed inputs/outputs: `consumption`, `minmax`, `stacks`, `layout`, `changeover`, `amr`, `simulation`. No FastAPI or I/O imports. API and AI layers only call the engine.
- **Alternatives:** separate `libs/engine` Python package; logic inside endpoints.
- **Why:** the jury scores calculation correctness – pure functions are easiest to unit test and to explain line by line; the AI agent (D8) reuses the very same functions as tools, so AI answers are always backed by the real calculation. Kept inside the backend (not a separate lib) to avoid extra packaging.
- **Verified:** design rule, enforced by code review and a test that imports engine without FastAPI.
- **Risk:** none.

## D4 – Simulation: precomputed, fixed time step (1 min)

- **Decision:** a simple loop over the week in 60 s steps: line consumes per variant mix at JPH, triggers fire at Min, AMR requests are queued and served by N AMRs with travel + handling time, changeovers swap materials. Output = time series (stock per material, open requests, AMR state, events). Frontend scrubs the timeline.
- **Alternatives:** SimPy discrete-event simulation; real-time streaming simulation.
- **Why:** a week = 10 080 steps × ~40 materials – milliseconds in Python. A plain loop is easier to test and to explain than SimPy; precomputing avoids websockets.
- **Verified:** order-of-magnitude estimate; AMR cycle ≈ 420 s ≫ 60 s step, so resolution is sufficient. If 1 min is too coarse for handling times, step goes to 10 s (still < 100 k steps).
- **Risk:** step-rounding errors around 30 s handling time. **Mitigation:** AMR timing tracked in exact seconds, only stock sampled per step.

## D5 – No database; normalised CSV + JSON files

- **Decision:** the importer converts the provided xlsx once into normalised **CSV** files committed in `apps/backend/data/` (`plan_line2.csv`, `variant_materials.csv`, `materials.csv`, `params_*.json`). Tabular data = CSV, nested scenario parameters = JSON. Joins (plan × converter × stack capacity) and aggregations (consumption per hour/shift) run in plain Python in memory – the data has only tens to hundreds of rows.
- **Alternatives:** SQLite, PostgreSQL, XML.
- **Why:** no query load, no concurrent writes, nothing must persist between runs – a DB would add migrations and ORM without benefit. CSV is diffable in Git, opens in Excel (mentors can check inputs) and the stdlib `csv` module reads it in one line. XML rejected: verbose, no schema benefit here, harder to edit.
- **Re-evaluated 2026-11-10:** DB only if we need saved scenarios or multi-user state; then **SQLite** (single file, no server, nothing to install – no "works on my machine" risk).
- **Risk:** CSV schema drift between importer and engine. **Mitigation:** pydantic models validate every row on load; test loads every committed CSV.

## D6 – API contract: OpenAPI → orval → TanStack Query hooks

- **Decision:** FastAPI exports `openapi.json`; orval generates a typed client + React Query hooks into `libs/queries` (same as navia). Every route has an explicit `operation_id`.
- **Alternatives:** hand-written fetch calls; tRPC (not possible with Python).
- **Why:** frontend and backend pairs work in parallel against the contract; type errors show up at compile time instead of during the demo.
- **Verified:** orval docs (react-query guide) – input may be a local file or `/openapi.json` URL; FastAPI `operation_id` controls generated hook names.
- **Risk:** stale client. **Mitigation:** `pnpm definitions` script + CI check `git diff --exit-code` after regeneration.

## D7 – Frontend: React + TypeScript + Vite (no SSR)

- **Decision:** Vite SPA, Tailwind CSS, shadcn/ui primitives in `libs/ui`, TanStack Query (from D6), Recharts for charts, plain SVG for supermarket layout and material flow, React Router for a few pages.
- **Alternatives:** Next.js (as in navia), Angular.
- **Why:** no SEO, no auth, no server rendering needed – Vite is faster to start and simpler to build. SVG gives full control over the generated layout grid without a canvas library.
- **Risk:** low.

## D7a – i18n and code style identical to navia

- **Decision:** translations with **`use-intl`** – the framework-agnostic core of next-intl (same `useTranslations` / `IntlProvider` API, no Next.js needed). Dictionaries `messages/sk.json` + `messages/en.json`. ESLint + Prettier config copied from navia (incl. `react/jsx-no-literals: error`, import ordering, `@nx/enforce-module-boundaries`), minus the `@next/next` plugin rules. Prettier: no semicolons, single quotes, trailing commas, Tailwind class sorting.
- **Alternatives:** next-intl (requires Next.js), react-i18next, no i18n.
- **Why:** team already knows next-intl API and navia lint rules; no-literals rule forces translatable UI from the start.
- **Verified:** next-intl docs "Core library" – next-intl is built on `use-intl`, which works in any React app via `IntlProvider` + `useTranslations`.
- **Copilot language:** UI locale is passed to the system prompt ("answer in {locale}"); English is the fallback because 8B models are weaker in Slovak.
- **Risk:** no-literals slows FE a bit. **Mitigation:** add keys as you go, one PR per page.

## D8 – AI integration: local open-source LLM with tool calling

- **Decision:** "Logistics copilot" chat panel. Backend runs a short agent loop: user message + tool definitions → model → backend executes requested engine function → result returned to model → final answer. A "Risk summary" button sends a fixed prompt through the same loop.
  - Runtime: **Ollama**, model **`qwen3:8b`** (fallback `llama3.1:8b`, upgrade `qwen3:14b`).
  - Client: `openai` Python package with `base_url=http://localhost:11434/v1` – Ollama is OpenAI-compatible.
  - Config via env: `LLM_BASE_URL`, `LLM_MODEL`, `LLM_API_KEY` ⇒ switch to a free hosted endpoint without code changes.
  - Tools (3, flat JSON schemas, MAG-51): `get_material_policy(material, jph?, amr_delay_s?)`, `simulate_scenario(scenario_id)`, `what_if(jph?, availability?, amr_delay_s?)` – fewer tools than first planned, an 8B model picks reliably from a small set.
- **Alternatives:** Anthropic / OpenAI APIs (paid – rejected), MCP server, ML forecasting, no AI.
- **Why:** satisfies the AI theme with real value (natural-language what-if analysis over the engine), costs nothing, works offline at the venue. The engine computes all numbers; the model only chooses tools and explains – an 8B model is adequate for that.
- **Verified:**
  - Ollama blog "Tool support": OpenAI-compatible endpoint accepts `tools`.
  - Ollama does **not** support forcing a tool via `tool_choice` – the model decides; handled by prompt + small toolset.
  - Hardware: dev laptop Apple M4, 24 GB RAM – `qwen3:8b` (~5 GB Q4) fits comfortably.
  - Free fallback: Groq free tier needs no credit card (per Groq community forum); limits are per model and modest – fine for a demo, not for load.
- **Risk:** small model calls a wrong tool or hallucinates numbers. **Mitigation:** few tools with flat schemas (avoid `anyOf` / nested `$ref`), low temperature, UI renders numbers from tool results (not from model text), max 5 loop iterations, golden prompts in tests with a mocked LLM.

## D9 – No streaming in v1

- **Decision:** `POST /api/chat` returns the final answer plus the list of executed tool calls (shown in UI as "steps").
- **Alternatives:** SSE token streaming.
- **Why:** with tool loops, streaming adds complexity for little demo value; local 8B answers in a few seconds. SSE = stretch goal.

## D10 – Testing strategy

- **Decision:**
  - Backend: `pytest` + `pytest-cov`; **coverage gate ≥ 80 % on `app/engine`**. Golden tests: hand-calculated values (spreadsheet) for 3–4 materials, one test per mandatory calculation and per mandatory scenario. API tests with FastAPI `TestClient`. AI loop tested with a fake LLM client (no model in CI).
  - Frontend: `vitest` + React Testing Library for components with logic (layout grid, priority badges, timeline). No e2e in v1 (Playwright = stretch).
- **Why:** calculations are what is scored; golden tests prove correctness to the jury.

## D11 – Code quality & CI

- **Decision:** Python: `ruff` (lint + format). TS: ESLint + Prettier + `tsc`. Husky + lint-staged pre-commit. GitHub Actions on PR: lint, typecheck, test, coverage gate, OpenAPI client freshness check.
- **Alternatives:** mypy (skipped – slows the team; pydantic covers boundaries).

## D12 – Workflow: Linear SCRUM + feature branches

- **Decision:** New Linear team for the hackathon; one cycle = the hackathon; epics: Data import, Engine, Simulation, API, Frontend, AI copilot, Demo & docs. Labels `FE`, `BE`, `AI`, `test`. Branch per issue from `development` using Linear's generated name (auto-links PR ↔ issue); Conventional Commits per `.claude/skills/commit/SKILL.md`.
- **Branch model:** `feat/<project>` (one per Linear project) `→ development` (integration) `→ main` (stable, demo-ready). Linear issues are commits in the project branch (`Refs: MAG-x`), not separate branches.
- **Merge policy:**
  - `feat/<project>` → `development`: CI green **and** approval of the master reviewer – **Lead BE** (backend projects), **Lead FE** (frontend projects), both for cross-area projects; **merge commit** – every branch commit (with detailed body and its timestamp) stays in history, PR body `Fixes MAG-…` closes all project issues. Squash was dropped because organizers require a regular commit schedule and detailed commit messages, which squash would hide.
  - `development` → `main`: at milestones (end of each time-plan phase, before demo); **merge commit, never squash** – squashing a long-lived branch rewrites hashes and makes `development` diverge from `main` (lesson from navia).
- **Why:** 4 people in parallel need visible ownership; Linear GitHub integration moves issues automatically; pair review takes ~5 min and catches calculation bugs; `main` always holds a working demo even if `development` is temporarily broken.
- **Setup:** GitHub default branch = `development`; rulesets on both (`development`: 1 approval + code owner review + resolved threads, merge commit only; `main`: PR + 1 approval, merge commit only); CI added as required check once it exists. `.github/CODEOWNERS` lists both leads (@Gougerik, @Fragalisious) everywhere, so a lead's own PR is approved by the other lead.

## D13 – AI dev tooling

- **Decision:** GitNexus index of this repo (impact analysis before edits), caveman mode for terse agent output, `AGENTS.md` as single source of agent rules, Linear MCP for issue management from the agent.
- **Why:** lower token cost and safer parallel edits by AI agents.

## D14 – Reproducible environment without Docker: pinned toolchain

- **Decision (re-evaluated 2026-11-10):** no Docker. Everything runs natively via `pnpm dev`; reproducibility comes from pinned toolchain and lockfiles:
  - Python: `uv` downloads the exact interpreter from `.python-version` (3.12) and installs from `uv.lock` (`uv sync --frozen`).
  - Node/TS: `.nvmrc` + `engines` (Node 24), `packageManager` field (pnpm via corepack), `pnpm-lock.yaml` (`pnpm install --frozen-lockfile`). TypeScript is transpiled by Vite/esbuild – no global tooling needed.
  - `.gitattributes` with `* text=auto eol=lf`, `.editorconfig` – no line-ending diffs between macOS/Windows.
  - CI on Ubuntu = reference environment; a change that only works locally fails the PR.
  - Ollama + `qwen3:8b` installed natively (Docker on macOS has no GPU/Metal access anyway).
- **Alternatives:** Docker Compose for BE + FE (considered, dropped), Dev Containers.
- **Why:** Python and TypeScript need no compiled native toolchain here (all backend dependencies are pure Python or ship prebuilt wheels for macOS, Windows, Linux), so lockfiles + pinned interpreters remove the "works on my machine" class of problems at a fraction of Docker's setup cost and without slow volume file-watching on macOS.
- **Risk:** a teammate on Windows hits path/shell differences. **Mitigation:** Nx targets use cross-platform commands only; README lists the 4 setup commands (`uv`, `nvm`, `corepack enable`, `ollama pull`).

---

## Domain decisions

### D15 – Plan input: bundled xlsx + upload

- **Decision:** the provided weekly plan is loaded at startup; user may upload another xlsx in the same format (`POST /api/plan/upload`). What-if scenarios change parameters (JPH, mix %, AMR delay, lead time, changeover time) – not the plan file.
- **Alternatives:** bundled only; editable plan grid in UI (~3–4 h FE).
- **Why:** shows "reads production plan" for real, upload reuses the same importer – ~1 h extra.

### D16 – Scope: Line 2 only

- **Decision:** engine is generic over `line_id`, but data, UI and tests target Line 2 (assignment: "supermarket pri linke 2").
- **Why:** Line 1 doubles validation and UI with no scoring benefit.

### D17 – Two-tier material flow

- **Decision:** `Existing SM` →(AMR, 200 m)→ `Line-2 SM` →(short hop)→ `point of use` (limited slots + changeover zone).
- **Alternatives:** one tier (Line-2 SM slots = points of use).
- **Why:** the assignment states both that the new SM stores material consumed by production **and** that points of use on the line lack capacity for all variants – only a two-tier model satisfies both. AMR parameters (4 km/h, 30 s, 2 stacks, 200 m) apply to tier 1; tier-2 hop distance: mentors confirmed that their "200 m" is the same leg as tier 1 – the Line-2 SM sits at the line, so the hop defaults to 0 m (configurable `tier2_distance_m`, not part of the AMR lead time).

### D18 – Safety stock: statistical on lead-time variability

- **Decision:** demand is deterministic (from plan); uncertainty comes from replenishment lead time.
  `SS = z × σ_LT × d`, `z(99.5 %, one-sided) = 2.576`, `σ_LT` = assumed 25 % of mean LT (configurable), `d` = demand rate of the material in the planning window.
  `Min = d × LT + SS`, `Max = Min + Q` (Q = AMR batch, ≤ 2 stacks), both rounded **up** to full stacks.
- **Alternatives:** time buffer (N extra AMR cycles); max of both.
- **Why:** directly ties to the required 99.5 % availability; `σ_LT` is the one explicit assumption and the "AMR delay" scenario shows its effect.
- **Verified:** standard normal quantile Φ⁻¹(0.995) = 2.5758.

### D19 – AMR fleet: computed minimum, used as default parameter

- **Decision:** `AMR_min = ceil( Σ transport trips/h × cycle_time / 3600 / utilisation )`, `trips/h = stacks/h / 2` (2-stack capacity), `cycle_time ≈ 420 s` (30 load + 180 travel + 30 unload + 180 return; empty-stack return combined with return trip), `utilisation = 0.85`. Simulation uses a parameter defaulting to `AMR_min`; user can lower it to show line-stop risk.
- **Why:** fleet size is not given; computing it turns a gap into a result.

### D20 – Line-side: one slot per material family + shared changeover zone

- **Decision:** 13 families (IS1, IS2, OS1, OS2, GRev, G3, G3-5/7, G4, G5, G6, G7 from the converter + G1, G2/Rev per mentors). Each slot holds N stacks of the **active variant's** material. Changeover zone (temporary positions) is shared; required size = max number of families that differ between consecutive variants (computed from the converter).
- **Changeover sequence:** new material staged in the changeover zone before `t_co − LT`; old material removed after last unit of the old variant; new material moved into the slot; reserve = configurable (default 5 min) inside the 20-min changeover window.
- **Alternatives:** slot per material variant – contradicts "no capacity for all variants at once".

## D21a – UI design: bare shadcn/ui

- **Decision:** default shadcn/ui theme and components; only the primary colour and the light page background (`#f3f3f3`, so white cards stand out) are changed via CSS variables. Charts use the shadcn `Chart` component (built on Recharts). The SVG supermarket layout reads the same CSS variables.
- **Alternatives:** custom design system, Figma mock-ups first, another component library.
- **Why:** zero design time – FE pair builds features from the first hour; consistent look for free.

## D21b – Observability: no Sentry / Prometheus

- **Decision:** no Sentry, no Prometheus. Instead: Python `logging` with one format, global FastAPI exception handler (clean error JSON), `GET /health` (also checks Ollama reachability), React error boundary + toast on API errors.
- **Alternatives:** Sentry (FE + BE), Prometheus + Grafana (as in navia).
- **Why:** local demo, no real users or traffic – metrics would have nothing to measure and errors are visible in the terminal. Setup ~45–60 min, not scored. Sentry is listed as a stretch goal for a real deployment.

## D21 – Final stack (pin current stable versions at scaffold time)

| Area | Packages | Not used (and why) |
|---|---|---|
| Monorepo | Nx, pnpm, husky, lint-staged, GitHub Actions | Nx Cloud (not needed) |
| Environment | pinned toolchain: `uv.lock`, `.python-version`, `pnpm-lock.yaml`, `.nvmrc`, `packageManager`, `.gitattributes` | Docker (D14) |
| Data | normalised CSV (tables) + JSON (scenario params), validated by pydantic | DB (D5), XML |
| Backend | Python 3.12 (via `uv python install`), FastAPI, uvicorn, pydantic v2, pydantic-settings, openpyxl, python-multipart, openai (client for Ollama) | ORM/DB (D5), SimPy (D4), Celery/Redis |
| Backend QA | pytest, pytest-cov, httpx (TestClient), ruff | mypy (D11) |
| Frontend | React, Vite, TypeScript, Tailwind CSS, bare shadcn/ui (Radix) incl. `Chart` (Recharts), TanStack Query, orval, use-intl, React Router, lucide-react | Zustand, TanStack Form (few inputs, server state lives in Query), custom design system |
| Observability | `logging`, exception handler, `/health`, React error boundary | Sentry, Prometheus, PostHog (D21b) |
| Frontend QA | vitest, @testing-library/react, jsdom, ESLint + Prettier (navia config) | Playwright (stretch) |
| AI | Ollama, `qwen3:8b` | paid APIs, LangChain/LiteLLM (a 60-line loop is enough) |

## Time plan (~20 h, 4 h common sleep block)

| Hours | BE pair | FE pair | Exit criterion |
|---|---|---|---|
| 0–1.5 | Nx + FastAPI skeleton, pinned toolchain, CI, data importer → normalised CSV | Vite app, `libs/ui`, i18n, routing shell, lint config | `pnpm dev` runs both on every laptop, CI green, Linear backlog filled |
| 1.5–6 | Engine: consumption, Min/Max/SS, stacks, area, AMR fleet + golden tests; API endpoints | Dashboard (Min/Max table, KPIs), SVG supermarket layout, generated client | Core calculations visible in UI from real data |
| 6–10 | Simulation loop, AMR queue + priority, changeover logic, 6 scenarios as JSON | Timeline scrubber, stock & time-to-stockout charts, AMR queue, changeover Gantt, flow view | All mandatory scenarios run end to end |
| 10–14 | **Sleep** | **Sleep** | – |
| 14–17 | AI copilot loop + tools + fake-LLM tests; coverage to ≥ 80 % | Copilot chat panel, scenario switcher, upload, polish | Copilot answers 3 demo questions correctly |
| 17–19 | Bug fixes, assumptions doc, README | Bug fixes, UI tests, SK/EN texts | Feature freeze at hour 18 |
| 19–20 | Demo script, slides, dry run (all) | | Recorded backup video of demo |

## Assumptions to confirm with Magna mentors

### Mentor answers (2026-11-10, MAG-19)

| Question | Answer | Effect |
|---|---|---|
| 1 piece per gearbox per material family? | **Yes, always one** | confirmed, no change |
| `G1`, `G2/Rev` missing from converter | **Same ratio – they are consumed** | importer adds `G1 (2_XX)` to every variant and `G2/Rev (2_<nn>)` matching the variant number (34/35/46); variants without a matching `G2/Rev` material (e.g. `56 …`) get none – logged |
| σ_LT real data? | no data (2026-11-11) | assumption 25 % of mean LT stays |
| Distance Line-2 SM → line (assumed 20 m) | **"200 m"**; 2026-11-11: it is the tier-1 AMR leg again, the Line-2 SM sits at the line | `tier2_distance_m` default 0 m (tier-2 move = load + unload, 60 s); AMR lead time and Min/Max unaffected |
| Stacking height | only one stack (2026-11-11) | one stack per floor position (MAG-25) |
| `Carton NEW` / `Inv. D3.6` rows | **Exclude** | importer drops them (golden values already assume this) |
| Normalise variant names (`56_H2` = `56 H2`) | **Yes** | confirmed |

1. ~~Each gearbox consumes **1 piece** of each mapped material family.~~ Confirmed.
2. ~~`G1` and `G2/Rev` excluded~~ – answered: consumed at the same ratio. Importer adds `G1 (2_XX)` to every variant and `G2/Rev (2_<nn>)` to variants numbered 34, 35 or 46; variants without a `G2/Rev` mapping are logged. Stored materials with known capacity are kept even with zero current stacks.
3. ~~Meaning of `Carton NEW` / `Inv. D3.6` rows~~ – answered: exclude. Importer drops and logs `Carton NEW` rows and rows without a variant type such as `Inv. D3.6` (MAG-16).
4. For MAG-25, one stack per supermarket floor position (mentors 2026-11-11: stacks are not stacked on each other). Allow configuring the count in the layout calculation. Full and empty stacks use separate positions, and rows have a 1.5 m aisle between them, matching the prototype. The reported area is the bounding rectangle including aisles.
5. Tier-2 distance: mentors said "200 m" and confirmed on 2026-11-11 that it is the same 200 m as tier 1 – the Line-2 SM is at the line, so the hop defaults to 0 m and a tier-2 move takes only load + unload. Transport mode of the hop open (assumed AMR speed if a distance is set).
6. Variability of AMR lead time (σ_LT): mentors have no real data (2026-11-11), so 25 % of the mean lead time stays (D18).
7. Empty-stack reserve is one AMR return batch (two stacks) per material. This keeps return capacity aligned with the two-stack AMR limit until real return-loop data is available.
8. Lead time = one full AMR loop (≈ 420 s), not only the 240 s delivery leg: a new request usually waits for an AMR that is still returning with empties. Conservative, matches the golden values (MAG-20).
9. Demand rate `d` for SS/Min = average rate over planned production time of the week (JPH × share of variants using the material). With 64–125 pcs per stack, rounding Min up to a full stack dominates, so peak-rate sizing gives the same stacks for the standard plan; the simulation checks peaks.
10. Shift timing: day shift 06:00–18:00, night shift 18:00–06:00 (next calendar day); the 0.5 h break sits in the middle of each shift. Configurable (`day_shift_start_s`, `shift_s`, `break_s`).
11. Line changeover (20 min) whenever variant type or drive differs from the previous slot, also across days; packaging change alone (Steel rack ↔ Carton NEW) is no changeover. Production that does not fit the day's shifts spills into the next shift window.
12. Converter has no drive column, so material demand is matched by variant type only (FWD and AWD of the same type consume the same materials).
13. Line side: one slot per material family holding `line_slot_stacks` (default 1) stacks of the running variant's material; families unused by the variant stay empty. The shared changeover zone holds stacks for the largest number of families that change between two consecutive variants of the plan (standard plan: 8, at 56 N2 ↔ 46 N2). With G1 and G2/Rev the line has 13 family slots.
14. Simulation (MAG-53): stock starts at Max; a request for one AMR batch is created when the stock position (stock + pieces already requested) reaches Min, so one material never has two open replenishments. A free AMR is busy for the full loop (`amr_cycle_s`) but the material arrives after load + drive + unload + delay (240 s by default); waiting for a free AMR adds to that. Empties ride back on the return leg (no own trip). Stock never goes negative – unmet demand is counted as stock-out time. `time_to_stockout` and `slack` use the planned consumption ahead (breaks and idle days included), not the average rate.
15. Below-trigger scenario: the low stock (`low_stock_ratio` × Min) is found when the line first needs that material, not at Monday 00:00 – otherwise the request would be served long before the line starts and the scenario would show nothing.
16. AMR dispatch (MAG-58): a free AMR takes the open request with the lowest *current* slack (`time_to_stockout − lead time`, recomputed every step), ties → oldest. `priority` is the request's rank in the open queue when it is raised (1 = most urgent); `slack_s` is the slack at creation. With the 600 s AMR-delay scenario this rule avoids the stock-out that FIFO dispatch causes.
17. Mix change → stack count (MAG-43, finding): per material Min is always 1 stack and Max 3 stacks, because lead-time demand + safety stock (~10 pcs at 55 JPH, also at peak rate) is far below one stack (64–299 pcs). Sizing by peak instead of average demand changes nothing (78 stacks either way), so we keep the average. Stack count, positions and area change only when the **set of variants** in the plan changes. The `mix_change` scenario therefore moves 100 % of 46 N2 to 56 N2: 78 → 54 full stacks, 138 → 92 positions, 104 → 65 m² (compact layout, assumption 20). Partial shifts (`mix_share` < 1) are supported but leave stacks unchanged.
18. Changeover planning (MAG-59): per changed family one stack of the new variant's material is staged from the Line-2 SM into the changeover zone at the line, and the old variant's stack is taken back after the changeover (a family the new variant does not use is only cleared). These tier-2 moves are served by their own vehicles (`tier2_fleet`, default 1, D17) with the same lowest-slack rule – not by the AMR loop – so changeovers do not starve replenishment; the AMR-loop delay does not apply to them. Preparation starts at `start − reserve − ceil(families / tier2_fleet) × tier-2 cycle` (tier-2 cycle = load + hop + unload + hop back = 60 s with the 0 m hop, 420 s with 200 m), i.e. 13 min before an 8-family changeover with one vehicle (61 min with 200 m); standard plan: every stack staged in time, 0 stock-outs.
19. Test scenarios (MAG-54, `data/scenarios.json`, end-to-end tests in `tests/test_scenarios.py`): *standard* – defaults, 0 stock-outs; *mix_change* – 46 N2 → 56 N2, fewer stacks; *changeover* – reserve 10 min, the 8-family 46 N2 → 56 N2 changeover staged in time; *below_trigger* – G4 (2_56) at 2 % of Min at first use → priority-1 request with negative slack; *amr_delay* – +300 s per trip, LT 720 s, larger SS, still 0 stock-outs; *multi_critical* – 60 JPH and four G materials of variant 56 at 2 % of Min at once → four negative-slack requests served one AMR loop apart in slack order, the last ones stock out. "Several critical materials" is modelled as simultaneous low stock, because with Min ≥ 1 stack the regular trigger always leaves positive slack.
20. Supermarket layout (MAG-44): each material family is one block of two back-to-back rows (full positions, then empty), so every position faces an AMR aisle; the changeover staging positions form their own block. Blocks are packed left to right into lanes with a 1.5 m aisle between lanes; the lane length is chosen so the footprint is closest to square (ties → smaller area). Outer faces border the hall's main road, which is not counted. Standard plan: 138 positions on 10.1 × 10.3 m = 104 m² (one row per material gave 5 × 51 m = 255 m²).
21. Copilot (MAG-51): at most 4 rounds of tool calls per question, then one more model call without tools for the answer. `what_if` and `get_material_policy` always recalculate the **bundled** (or last uploaded) plan with the given parameters; `simulate_scenario` uses the scenario's own params. A material can be named by its id or by its family when only one material of that family is planned (`G1`); otherwise the tool returns the candidates. Thinking is switched off with `reasoning_effort: "none"` (`LLM_REASONING_EFFORT`) – Ollama ignores qwen3's `/no_think` prompt switch; measured on the M4 laptop: 42–68 s → 8–15 s per question. `/no_think` stays in the prompt for other qwen3 hosts and a `<think>` block that still arrives is removed. The prompt asks for Slovak "(not Czech)" – without it the 8B model mixes in Czech words. LLM unreachable or model not pulled → 503, other LLM errors → 502.
22. Point-of-use replenishment trigger (MAG-69): the line slot of a family holds `line_slot_stacks` stacks of the running variant's material, refilled from the Line-2 SM by the tier-2 hop. The next stack is requested when the pieces left at the point of use fall to `line_trigger = ceil(d × T + z × σ_ratio × T × d)`, with T = tier-2 delivery (load + hop + unload = 60 s by default), the same z and σ ratio as Min (D18), and at most the slot capacity. Standard plan at 55 JPH: 1–2 pcs (1–7 pcs with a 200 m hop), i.e. a few minutes of consumption, because the hop is short. The week simulation models the Line-2 SM stock (tier 1) and the changeover moves (tier 2). Regular slot refills are not simulated: one stack every 1.4–28 h per family keeps the tier-2 vehicle mostly idle (assumption, not verified in the simulation).

## Decision log

| # | Date | Decision | Decided by |
|---|---|---|---|
| D1–D14 | 2026-11-10 | Initial draft | team 9 |
| D1 | 2026-11-10 | Nx `run-commands` + uv instead of `@nxlv/python` | team 9 |
| D7a | 2026-11-10 | `use-intl`, navia ESLint/Prettier, no JSX literals | team 9 |
| D12 | 2026-11-10 | Merge = CI green + 1 pair approval | team 9 |
| D12 | 2026-11-10 | Feature PRs → `development` with review + squash; `development` → `main` merge commit at milestones | team 9 |
| D12 | 2026-11-10 | Organizer rules (commit schedule, detailed commit bodies): squash disabled, merge commit everywhere; commit body mandatory | team 9 |
| D12 | 2026-11-10 | One Linear project = one branch; review by Lead BE / Lead FE (master reviewers) | team 9 |
| D12 | 2026-11-10 | Lead BE = Jakub (+ MajO on BE), Lead FE = Hubert Holeczy (+ Tana on FE) | team 9 |
| D14 | 2026-11-10 | Demo on M4 laptop, local Ollama | team 9 |
| D4, D15–D20 | 2026-11-10 | Precomputed simulation, plan upload, Line 2, two tiers, statistical SS, computed AMR fleet, family slots | team 9 |
| D5 | 2026-11-10 | Data as CSV + JSON, SQLite only if persistence needed | team 9 |
| D14 | 2026-11-10 | Docker considered and dropped; reproducibility via pinned interpreters + lockfiles + Linux CI | team 9 |
| D21a, D21b | 2026-11-10 | Bare shadcn/ui design; no Sentry/Prometheus (logging + health check instead) | team 9 |
| D16–D17 | 2026-11-10 | Mentor answers: G1/G2-Rev consumed (1:1), Carton NEW / Inv. D3.6 excluded, tier-2 distance 200 m | Magna mentors |
| D17, assumptions 4–6 | 2026-11-11 | Mentor answers: tier-2 hop 0 m (Line-2 SM at the line), no σ_LT data, one stack per position, a working-app demo instead of a code walk-through | Magna mentors |

## Stretch goals (only if core is done)

SSE streaming chat · Playwright e2e · SQLite saved scenarios · MCP server exposing engine tools · Excel export of Min/Max table · Sentry for a real deployment.

## Sources

- `@nxlv/python` README – https://cdn.jsdelivr.net/npm/@nxlv/python@23.0.0/README.md
- uv FastAPI guide – https://docs.astral.sh/uv/guides/integration/fastapi/
- Ollama tool support – https://registry.ollama.ai/blog/tool-support
- Orval React Query guide – https://orval.dev/docs/guides/react-query
- Groq free tier (community) – https://community.groq.com/t/is-there-a-free-tier-and-what-are-its-limits/790
- next-intl core library (`use-intl`) – https://next-intl.dev/docs/environments/core-library
