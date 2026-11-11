# Plan

Live task tracking: Linear team **MAG** (workspace "magna-hackaton-susienka"). This file is the overview; update the status column at each milestone.

## Team

| Member | Role | Main projects |
|---|---|---|
| Jakub | Lead BE, master reviewer backend | Setup, Calculation engine, Simulation & AMR, AI copilot |
| MajO | Backend | Data import, Calculation engine |
| Hubert Holeczy | Lead FE, master reviewer frontend | Setup, Frontend foundation, Simulation views |
| Táňa | Frontend | Dashboard & supermarket layout, golden values |

## Milestones

| Milestone | Target (h from kickoff) | Content | Release | Status |
|---|---|---|---|---|
| M0 Setup | ~1.5 | Nx monorepo, FastAPI + Vite skeletons, lint, CI, API contract | – | done (#3–#5) |
| M1 Core calculations | ~6 | import, consumption, Min/Max, SS, stacks, area, AMR fleet, line-side; dashboard, layout, flow | `development → main` | released 2026-11-10 (smoke test: `docs/smoke-test-m1.md`) |
| M2 Simulation & AMR | ~10 | week simulation, AMR requests + priority, changeover, 6 scenarios = full MVP | `development → main` | released 2026-11-11 (smoke test: `docs/smoke-test-m2.md`) |
| – Sleep | 10–14 | | | |
| M3 AI copilot | ~17 | chat with tool calling, polish, demo material (risk summary dropped – out of scope) | `development → main` | released 2026-11-11 (smoke test: `docs/smoke-test-m3.md`) |
| Freeze | 18 | bug fixes, docs, manuals, CHANGELOG | `development → main` | released 2026-11-11 as *Final – Demo* (MAG-72–76), update *Final – Mentor answers* (MAG-78, MAG-79) |
| Demo | 19–20 | demo script, slides, backup video, zip submission | final | |

## Projects and branches

| Linear project | Branch | Lead | Batch |
|---|---|---|---|
| Setup & tooling | `feat/setup` | Jakub + Hubert | 1 |
| Data import | `feat/data-import` | Jakub | 1 |
| Calculation engine | `feat/engine` | Jakub | 1 |
| Frontend foundation | `feat/frontend-foundation` | Hubert | 1 |
| Dashboard & supermarket layout | `feat/dashboard-layout` | Hubert | 1 |
| Demo & documentation | `docs/demo` | Jakub | 1–3 |
| Simulation & AMR | `feat/simulation` | Jakub | 2 |
| Simulation views | `feat/simulation-views` | Hubert | 2 |
| AI copilot | `feat/ai-copilot` | Jakub + Hubert | 2–3 |

Batch 1 hour plan: [`KICKOFF.md`](KICKOFF.md).

## Batch 3 – M3 and demo

Sleep 03:00–07:00. Done = merged to `development`; M3 release after the freeze.

| When | Task | Owner | Linear |
|---|---|---|---|
| before sleep | Bring the copilot agent loop back (revert of #22 on `feat/ai-copilot`), PR → development | Hubert (review Jakub) | MAG-51 |
| before sleep | Pull `qwen3:8b`, ask the three suggested questions, note answer time and wrong tool choices | Jakub | MAG-51 |
| before sleep | Demo plan `docs/demo/demo-plan-mix.xlsx` + demo script `docs/demo-script.md` | Jakub | – |
| 07:00 | Copilot fixes from the real-model test (prompt, tool errors as results, G4 ambiguity) | Jakub | MAG-61 |
| 07:00 | User manual §7 copilot (real model, limits of the 8B model) + system manual (Ollama) | Táňa | MAG-39 |
| 07:00 | Slides (problem, solution, numbers, architecture, assumptions) – max 6 | Hubert + Táňa | MAG-62 |
| 08:30 | Freeze: only bug fixes; README, docs checklist, Slovak docx final numbers | all | – |
| 09:00 | Smoke test M3 (M2 checklist + copilot), release `development → main` | Jakub + Hubert | – |
| 09:30 | Backup video of the demo script, two rehearsals with a timer | Jakub + Hubert | MAG-63 |
| end | Repository `.zip` via the organizers' form | Jakub | MAG-41 |

Mentor answer (2026-11-11): tier-2 distance is the same 200 m as the AMR loop, so the hop is 0 m (MAG-79).

## Organizer requirements checklist

- [x] private GitHub repo, organizers invited (erik.kajati, dominik.chovanec, samuel.madaras)
- [x] first commit pushed before 18:00
- [x] regular commits with detailed messages throughout (merge commits keep history; commitlint enforces a body)
- [ ] docs: README, AGENTS, architecture, product, plan, decisions, CHANGELOG, user manual, system manual
- [ ] repository submitted as `.zip` via the organizers' form at the end
