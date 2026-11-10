# Changelog

All notable changes, grouped by milestone release (`development → main`). Format based on [Keep a Changelog](https://keepachangelog.com/); commits follow Conventional Commits.

## [Unreleased]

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

- **M2 – Simulation & AMR** (~h10)
- **M3 – AI copilot** (~h17)
