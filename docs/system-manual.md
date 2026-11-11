# System manual

Install, run, configure, test and troubleshoot. Commands verified on 2026-11-10 (MAG-14).

## 1. Requirements

| Tool | Version | Install (macOS) |
|---|---|---|
| Node.js | from `.nvmrc` (24) | `nvm install && nvm use` |
| pnpm | from `package.json` `packageManager` | `corepack enable` |
| Python | from `apps/backend/.python-version` (3.12) | installed automatically by `uv` |
| uv | latest | `brew install uv` |
| Ollama | latest | `brew install ollama` |
| LLM model | `qwen3:8b` (~5 GB) | `ollama pull qwen3:8b` |

Windows: `winget install astral-sh.uv Ollama.Ollama`, Node via nvm-windows.

## 2. Install

```bash
git clone git@github.com:Gougerik/magna-hackaton-susienka.git
cd magna-hackaton-susienka
pnpm install --frozen-lockfile
(cd apps/backend && uv sync --frozen)
cp .env.example .env
```

## 3. Configuration (`.env`)

| Variable | Default | Meaning |
|---|---|---|
| `LLM_BASE_URL` | `http://localhost:11434/v1` | OpenAI-compatible endpoint (Ollama) |
| `LLM_MODEL` | `qwen3:8b` | model name |
| `LLM_API_KEY` | `ollama` | any value for Ollama; real key for a hosted endpoint |
| `LLM_TIMEOUT_S` | `120` | seconds per LLM call; a timeout answers 503 (copilot offline) |
| `LLM_REASONING_EFFORT` | `none` | sent as `reasoning_effort`; `none` turns qwen3 thinking off in Ollama (answers in seconds); empty = not sent |
| `LOG_LEVEL` | `INFO` | Python `logging` level of the backend |

The backend reads `.env` from the repo root (`apps/backend/app/settings.py`); missing variables fall back to the defaults above.

Backend Nx targets: `dev` (uvicorn :8000 with reload), `test` (pytest + coverage), `lint` (ruff check + format check), `format`, `openapi` (writes `apps/backend/openapi.json`).

Logistics parameters (JPH, AMR, availability…) are defaults in `LogisticsParams` and can be overridden per request (`ScenarioParams`).

## 4. Run

```bash
ollama serve            # if not running as a service
pnpm dev                # frontend http://localhost:5173, API http://localhost:8000/docs
```

## 5. Test and lint

```bash
pnpm nx test backend    # pytest + coverage (engine ≥ 80 %)
pnpm nx test frontend   # vitest
pnpm nx run-many -t lint typecheck
pnpm definitions        # regenerate openapi.json + libs/queries after API changes
pnpm exec prettier --write <files>   # format TS/JSON/CSS (config in .prettierrc)
```

Git hooks (husky, installed by `pnpm install`):
- `pre-commit` → lint-staged: ESLint `--fix` + Prettier on staged `*.ts(x)`, `ruff check --fix` + `ruff format` on staged backend `*.py`.
- `commit-msg` → commitlint: Conventional Commit, scope from `.claude/skills/commit/SKILL.md`, header ≤ 72 chars, **body required**.

Hooks need `pnpm` (and `uv` for Python files) on `PATH`. With nvm, GUI git clients may not see it – commit from a terminal, or add `export NVM_DIR="$HOME/.nvm"; . "$NVM_DIR/nvm.sh"` to `~/.config/husky/init.sh`.

## 6. Data

- Input xlsx: `Zadanie 6 - Inteligentný logistický supermarket/` (read-only).
- Normalised CSV: `apps/backend/data/` – regenerate with the importer CLI (MAG-16, MAG-17).

Regenerate the Line 2 plan from `apps/backend`:

```bash
uv run python -m app.importers.plan "../../Zadanie 6 - Inteligentný logistický supermarket/7DCT_HDT - production plan weekly example.xlsx" data/plan_line2.csv
```

Regenerate the converter and stack capacities from `apps/backend`:

```bash
uv run python -m app.importers.supermarket "../../Zadanie 6 - Inteligentný logistický supermarket/SM_layout_existujuci.xlsx" data/variant_materials.csv data/materials.csv
```

## 7. Troubleshooting

| Symptom | Fix |
|---|---|
| `/health` shows `ollama: unreachable` | start `ollama serve`, check `LLM_BASE_URL` |
| Copilot page says "Copilot is offline" | `POST /api/chat` answered 503: start `ollama serve`, `ollama pull qwen3:8b`, check `LLM_BASE_URL` / `LLM_MODEL`; the `detail` in the response says which |
| Copilot slow | use smaller model or a free hosted OpenAI-compatible endpoint via `.env` |
| Frontend types out of date | `pnpm definitions` |
| `uv sync` fails | `uv python install` then retry |
| backend: `[Errno 48] Address already in use` | an old uvicorn still runs: `lsof -nP -iTCP:8000 -sTCP:LISTEN`, then `kill <pid>` |
| GitNexus rewrote `AGENTS.md` / created `CLAUDE.md` block | always run `npx gitnexus analyze --skip-agents-md --skip-skills`; `git checkout AGENTS.md CLAUDE.md` |
| Commit rejected by `commit-msg` | add a body (2–6 lines) and use a scope from the commit skill table |
| `pnpm: command not found` in a git hook | see "Git hooks" above (nvm not loaded) |
