# System manual

Install, run, configure, test and troubleshoot. The clean-clone verification record is in section 8.

## 1. Requirements

| Tool      | Version                                    | Install (macOS)                 |
| --------- | ------------------------------------------ | ------------------------------- |
| Node.js   | from `.nvmrc` (24)                         | `nvm install && nvm use`        |
| pnpm      | from `package.json` `packageManager`       | `corepack enable`               |
| Python    | from `apps/backend/.python-version` (3.12) | installed automatically by `uv` |
| uv        | latest                                     | `brew install uv`               |
| Ollama    | latest                                     | `brew install ollama`           |
| LLM model | `qwen3:8b` (~5 GB)                         | `ollama pull qwen3:8b`          |

Windows: `winget install astral-sh.uv Ollama.Ollama`, Node via nvm-windows.

## 2. Install

```bash
git clone git@github.com:Gougerik/magna-hackaton-susienka.git
cd magna-hackaton-susienka
git switch development
nvm install && nvm use
corepack enable
pnpm install --frozen-lockfile
(cd apps/backend && uv sync --frozen)
cp .env.example .env
```

## 3. Configuration (`.env`)

| Variable               | Default                     | Meaning                                                                                                      |
| ---------------------- | --------------------------- | ------------------------------------------------------------------------------------------------------------ |
| `LLM_BASE_URL`         | `http://localhost:11434/v1` | OpenAI-compatible endpoint (Ollama)                                                                          |
| `LLM_MODEL`            | `qwen3:8b`                  | model name                                                                                                   |
| `LLM_API_KEY`          | `ollama`                    | any value for Ollama; real key for a hosted endpoint                                                         |
| `LLM_TIMEOUT_S`        | `120`                       | seconds per LLM call; a timeout answers 503 (copilot offline)                                                |
| `LLM_REASONING_EFFORT` | `none`                      | sent as `reasoning_effort`; `none` turns qwen3 thinking off in Ollama (answers in seconds); empty = not sent |
| `LOG_LEVEL`            | `INFO`                      | Python `logging` level of the backend                                                                        |

The backend reads `.env` from the repo root (`apps/backend/app/settings.py`); missing variables fall back to the defaults above.

Backend Nx targets: `dev` (uvicorn :8000 with reload), `test` (pytest + coverage), `lint` (ruff check + format check), `format`, `openapi` (writes `apps/backend/openapi.json`).

Logistics parameters (JPH, AMR, basket dimensions, layout and changeover settings) are defaults in `ScenarioParams` in `apps/backend/app/domain/models.py`. Requests can override them. Dashboard parameters apply to Dashboard and Layout; the simulation pages use the selected scenario.

## 4. Run

```bash
ollama pull qwen3:8b    # once, after installing Ollama
ollama serve            # if not running as a service
pnpm dev                # frontend http://localhost:5173, API http://localhost:8000/docs
```

The logistics pages work while Ollama is offline. Visit `/health` on port 8000 to check backend status and model-server reachability. `ollama: reachable` checks the server connection; use `ollama list` to confirm that the configured model is installed. Stop the development processes with Ctrl+C.

## 5. Test and lint

```bash
pnpm nx test backend    # pytest + coverage (engine ≥ 80 %)
pnpm nx test frontend   # vitest
pnpm nx run-many -t lint typecheck
pnpm nx build frontend  # vite build into apps/frontend/dist (CI runs it on every PR)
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

| Symptom                                                  | Fix                                                                                                                                                      |
| -------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `/health` shows `ollama: unreachable`                    | start `ollama serve`, check `LLM_BASE_URL`                                                                                                               |
| Copilot page says "Copilot is offline"                   | `POST /api/chat` answered 503: start `ollama serve`, `ollama pull qwen3:8b`, check `LLM_BASE_URL` / `LLM_MODEL`; the `detail` in the response says which |
| Copilot slow                                             | use smaller model or a free hosted OpenAI-compatible endpoint via `.env`                                                                                 |
| Frontend types out of date                               | `pnpm definitions`                                                                                                                                       |
| `uv sync` fails                                          | `uv python install` then retry                                                                                                                           |
| backend: `[Errno 48] Address already in use`             | an old uvicorn still runs: `lsof -nP -iTCP:8000 -sTCP:LISTEN`, then `kill <pid>`                                                                         |
| GitNexus rewrote `AGENTS.md` / created `CLAUDE.md` block | always run `npx gitnexus analyze --skip-agents-md --skip-skills`; `git checkout AGENTS.md CLAUDE.md`                                                     |
| Commit rejected by `commit-msg`                          | add a body (2–6 lines) and use a scope from the commit skill table                                                                                       |
| `pnpm: command not found` in a git hook                  | see "Git hooks" above (nvm not loaded)                                                                                                                   |

## 8. Clean-clone verification (2026-11-11, MAG-39)

Verified from commit `4603261` on macOS arm64 in a new `git clone --no-local` checkout, with a newly created backend virtual environment and newly installed workspace dependencies. The package cache was reused. Tool versions were Node 24.22.1, pnpm 12.14.0, uv 0.13.7 and Python 3.12.16. The Node, pnpm and Python major versions match the repository pins. Node and uv must be on `PATH` before dependency installation so package lifecycle scripts and Nx targets can find them.

| Command or check                                | Observed result                                                       |
| ----------------------------------------------- | --------------------------------------------------------------------- |
| `pnpm install --frozen-lockfile`                | Completed, including Husky setup                                      |
| `cd apps/backend && uv sync --frozen`           | Created the Python environment from `uv.lock`                         |
| `cp .env.example .env`                          | Used the committed configuration defaults                             |
| `pnpm dev`                                      | Started Vite on 5173 and uvicorn on 8000                              |
| `pnpm nx run-many -t lint typecheck test build` | All four projects passed their available targets                      |
| Backend tests                                   | 134 passed, engine coverage 98 % (80 % required)                      |
| Frontend tests                                  | 65 passed                                                             |
| Shared UI tests                                 | 3 passed                                                              |
| `pnpm definitions`                              | Regenerated the contract/client with no tracked diff                  |
| Both importer commands in section 6             | Read the original workbooks and wrote CSV to temporary output paths   |
| `GET http://localhost:8000/health`              | `status: ok`, `ollama: unreachable`                                   |
| Browser smoke test                              | Opened all six pages, standard simulation and below-trigger AMR queue |

The screenshots in `docs/img/` come from this checkout, using real bundled data. Ollama was offline on the verification machine, so the copilot screenshot shows its initial question form. Live model responses and the `ollama pull` / `ollama serve` commands still require the demo machine's Ollama installation. Backend-owner review of this verification record is requested from Jakub/MajO in MAG-39.
