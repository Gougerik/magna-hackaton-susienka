# magna-hackaton-tim-9

**Intelligent Logistic Supermarket** – hackathon assignment #6 (TUKE × Magna), team 9.

Data-driven digital concept that turns the weekly production plan of assembly **Line 2** into:
material consumption forecast → Min/Max & safety stock → number of stacks (štaple) → size and layout of a new
line-side supermarket → replenishment triggers → changeover plan → prioritised AMR transport requests,
so that material is at the right place, at the right time, in the right quantity – without manual planning and without line stop.
A local AI copilot answers what-if questions on top of the calculation engine.

## Documentation

| Document | For whom |
|---|---|
| [`docs/Navrh_riesenia_Tim9.docx`](docs/Navrh_riesenia_Tim9.docx) | **Start here** – Slovak summary: what, how, why, time plan, assumptions |
| [`docs/findings.md`](docs/findings.md) | **What we found** – key findings with numbers, data issues in the inputs, constraints and risks, open questions |
| [`docs/decisions.md`](docs/decisions.md) | Detailed architecture & technology decisions D1–D21 with alternatives, verification and risks |
| [`AGENTS.md`](AGENTS.md) | Rules and domain knowledge for AI coding agents (and humans) |
| [`docs/KICKOFF.md`](docs/KICKOFF.md) | Prompt each team member gives their AI agent to start working |
| [`docs/product.md`](docs/product.md) | Problem, users, features, demo flow, scope |
| [`docs/architecture.md`](docs/architecture.md) | Components, copilot sequence, AMR request lifecycle, material flow, API, data model (Mermaid diagrams) |
| [`docs/plan.md`](docs/plan.md) | Team, milestones, projects/branches, organizer checklist |
| [`docs/user-manual.md`](docs/user-manual.md) | How to use the app |
| [`docs/system-manual.md`](docs/system-manual.md) | Install, run, configure, test, troubleshoot |
| [`CHANGELOG.md`](CHANGELOG.md) | Changes per milestone release |
| [`Zadanie 6 - …/`](./Zadanie%206%20-%20Inteligentný%20logistický%20supermarket/) | Original assignment and input data (read-only) |

## Features (expected outputs)
- Import of the weekly production plan (bundled or uploaded xlsx), variant → material converter and stack capacities.
- Consumption per material over time from the production mix at 55 JPH.
- Min, Max, safety stock and replenishment trigger per material (target availability ≥ 99.5 %).
- Number of full and empty stacks per material, total supermarket capacity and floor area.
- Generated SVG layout of the Line 2 supermarket and material flow to points of use.
- Line-side slots per material family + changeover zone; changeover timeline (remove old → deliver new → reserve).
- Auto-generated AMR transport requests prioritised by time-to-stockout; computed minimum AMR fleet.
- Week simulation with timeline: stock levels, time-to-stockout, open AMR requests.
- Six mandatory test scenarios plus a longer-changeover scenario, switchable in the UI.
- **Logistics copilot** – chat backed by a local LLM that calls engine functions and explains results.

## Tech stack

| Layer | Choice |
|---|---|
| Monorepo | Nx + pnpm (Python wired via `nx:run-commands` + uv) |
| Backend | Python 3.12, FastAPI, pydantic v2, openpyxl |
| Data | Normalised CSV + JSON files, no database |
| Frontend | React, TypeScript, Vite, Tailwind, shadcn/ui, TanStack Query (orval), React Router, Recharts, use-intl (sk/en) |
| AI | Ollama + `qwen3:8b` (local, free), OpenAI-compatible client, tool calling |
| Quality | pytest + coverage, ruff, vitest + Testing Library, ESLint + Prettier, GitHub Actions |

Why each choice was made: see [`docs/decisions.md`](docs/decisions.md).

## Architecture

```
 xlsx ──► importers ──► data/*.csv ──► engine (pure functions) ──► sim (week, 60 s step)
                                          ▲            │
                              ai/ agent loop (tools)    ▼
                                 ▲   │              FastAPI REST ──openapi.json──► orval ──► libs/queries
                       Ollama ◄──┘   └───────────────────┘                                     │
                     (qwen3:8b)                                                     React + Vite frontend
                                                       dashboard · SVG layout · timeline · AMR queue · copilot chat
```

Material flow (two tiers): `Existing SM` →(AMR, 200 m)→ `Line-2 SM` →(short hop)→ `point of use` (+ changeover zone).

## Getting started

> No Docker: the pinned toolchain (`.nvmrc`, `packageManager`, `apps/backend/.python-version`, lockfiles) makes every laptop identical. Linux CI is the reference.

Prerequisites (once per machine):

```bash
brew install uv ollama           # Windows: winget install astral-sh.uv Ollama.Ollama
nvm install && nvm use           # Node version from .nvmrc
corepack enable                  # pnpm version from package.json "packageManager"
ollama pull qwen3:8b             # ~5 GB local model
```

Run:

```bash
pnpm install --frozen-lockfile
(cd apps/backend && uv sync --frozen)
cp .env.example .env             # LLM_BASE_URL=http://localhost:11434/v1, LLM_MODEL=qwen3:8b
pnpm dev                         # frontend http://localhost:5173, API docs http://localhost:8000/docs
```

Tests: `pnpm nx test backend` · `pnpm nx test frontend` · everything CI runs: `pnpm nx run-many -t lint typecheck test build` · after API changes: `pnpm definitions`. Full command list: [AGENTS.md](AGENTS.md#commands), troubleshooting: [system manual](docs/system-manual.md).

## Workflow
- SCRUM board in Linear (team `MAG`): one **project** = one branch `feat/<project>` from `development`; issues = commits (`Refs: MAG-x`).
- `feat/<project> → development`: review by Lead BE / Lead FE (master reviewer) + CI green, **merge commit** (history with every commit is preserved – the jury reads it).
- `development → main`: at milestones (demo-ready), **merge commit**.
- Conventional Commits `type(scope): subject` – full rules, scopes and examples in [`.claude/skills/commit/SKILL.md`](.claude/skills/commit/SKILL.md).

## Assumptions and open questions
Listed in [`docs/decisions.md`](docs/decisions.md#assumptions-to-confirm-with-magna-mentors) – to be confirmed with Magna mentors.

## Team
Tím 9

| Role | Member |
|---|---|
| Backend lead (master reviewer BE) | Jakub |
| Backend | MajO |
| Frontend lead (master reviewer FE) | Hubert Holeczy |
| Frontend | Tana |
