# Kickoff prompt for team agents

Each team member pastes the prompt below into their AI coding agent (Claude Code, Codex, Cursor…). Replace `<NAME>` and `<EMAIL>` with your own and set the model from the table below.

| Member | Role | Linear email | First moves (in order) | Model (see AGENTS.md "Model choice") |
|---|---|---|---|---|
| Jakub | Lead BE | jakub@webcoder.sk | MAG-19 mentor questions → MAG-5 Nx workspace (push to `feat/setup` ASAP) → MAG-12 → MAG-10 → MAG-9 | Sonnet for setup/CI; **Opus** for API contract and engine (MAG-10, 21–23, 28) |
| MajO | BE | majkomadar123@gmail.com | until `feat/setup` is merged: explore the xlsx files and prototype the importers (MAG-16, MAG-17) as plain Python; then MAG-15 → 16 → 17 → 18 on `feat/data-import`; then MAG-24 → 25 → 26 → 27 on `feat/engine` | Sonnet for importers; **Opus** for engine (MAG-24–27) |
| Hubert | Lead FE | hubertholeczy@gmail.com | once MAG-5 is on `feat/setup`: MAG-13 → MAG-8 on `feat/setup`; then MAG-29 → 31 → 32 on `feat/frontend-foundation` | Sonnet |
| Táňa | FE | 1tana.rusnakova@gmail.com | MAG-20 golden values in Excel **by hand, no AI** → MAG-30 on `feat/frontend-foundation` → MAG-33 → 35 → 34 → 36 on `feat/dashboard-layout` | Sonnet; **Opus** for SVG layout + flow (MAG-35, 36); Haiku for filling translations |

## Batch 1 plan (hours from kickoff)

Goal of batch 1 = **milestone M1 "Core calculations"**: real data → consumption, Min/Max, safety stock, stacks, supermarket area → visible in the UI as table, KPIs, SVG layout and material flow. First release `development → main`.

| Hours | Jakub (Lead BE) | MajO (BE) | Hubert (Lead FE) | Táňa (FE) | Merge to `development` |
|---|---|---|---|---|---|
| 0–1.5 | mentor questions, MAG-5, 12, 10 | read xlsx, prototype importers | MAG-13, 8 (same branch `feat/setup`) | MAG-20 golden values (Excel) | **~1.5 h `feat/setup`** (each lead approves the other) |
| 1.5–3.5 | MAG-9 CI, MAG-21–23 engine with fixtures | MAG-15–18 data import | MAG-29, 31, 32 | MAG-30 i18n (on `feat/frontend-foundation`), then start MAG-33 against stub API | **~3.5 h `feat/data-import`, `feat/frontend-foundation`** |
| 3.5–6 | MAG-28 wire engine to API, review; create batch 2 issues | MAG-24–27 (on `feat/engine`, shared with Jakub) | review, help with MAG-34/36, prepare batch 2 FE | MAG-33, 35, 34, 36 | **~6 h `feat/engine`, `feat/dashboard-layout`** → release **M1** to `main` |

Critical path: MAG-5 → MAG-12 → MAG-10 (API contract) → everybody else. Jakub pushes each of them to `feat/setup` as soon as it works and comments in Linear.

Next milestones (batch 2, issues created at ~h4–5):
- **M2 "Simulation & AMR" (~h10)** – week simulation, AMR requests + priority, changeover timeline, 6 mandatory scenarios. = full assignment MVP.
- sleep h10–14
- **M3 "AI copilot" (~h17)** – chat with tool calling, risk summary; feature freeze h18; demo prep h19–20.

---

## Prompt

```text
You are my coding agent for the Magna hackathon (team 9, "Intelligent logistic supermarket").
I am <NAME>, Linear user <EMAIL>. We have ~16 working hours; prefer the simplest solution that satisfies the assignment.

1. Setup
   - Repo: git@github.com:Gougerik/magna-hackaton-susienka.git (default branch `development`). Clone it if needed, then `git switch development && git pull`.
   - Read fully before doing anything: AGENTS.md, docs/decisions.md, .claude/skills/commit/SKILL.md.
     These are binding rules (stack, architecture, branch model, commit format, Linear coordination). Do not contradict them.
   - Make sure you can use the Linear MCP (workspace "magna-hackaton-susienka", team MAG). If it is not connected, tell me how to connect it and stop.
   - Check my local toolchain against README "Getting started" (uv, Node via .nvmrc, corepack/pnpm, Ollama + qwen3:8b). Tell me what is missing; do not install global tools without asking.

2. Find my work
   - In Linear list issues of team MAG assigned to me, state Todo/In Progress, sorted by priority.
   - For each, read the project description (branch name `feat/<project>`, "Done when", reviewer) and the "blocked by" relations.
   - Show me a short plan: which issue first, which are blocked and by what, which project branch.

3. Work loop (after I confirm the plan)
   - Branch: the PROJECT branch from the project description. If it does not exist on origin, create it from `origin/development` and push it. If it exists, check it out and `git pull --rebase`. Never use Linear's per-issue branch names. Never commit to `development` or `main`.
   - Before starting an issue: read its comments and blockers; skip it if a blocker is not Done. Move it to In Progress.
   - Implement exactly the acceptance criteria. Engine code = pure functions; tests next to the change (golden values, TestClient, vitest). Frontend: no JSX literals, texts in messages/sk.json + en.json.
   - Before committing run lint + tests of the touched project (`pnpm nx lint <p>`, `pnpm nx test <p>`), and GitNexus impact/detect_changes if the repo is indexed.
   - Commit per the commit skill: `type(scope): subject`, footer `Refs: MAG-<n>`, AI co-author trailer. Small commits; `git pull --rebase` before every push (others may share the branch).
   - After pushing: comment on the Linear issue (what was done, commit SHA, how tested, what it unblocks, open questions), move it to Done. If you changed something others depend on (API schema, CSV columns, domain models), comment on the dependent issues and mention their assignee.
   - Stop and ask me when: requirements are unclear, a decision would contradict docs/decisions.md, you are blocked, or a step is destructive.

4. Finishing a project
   - When all issues of the project meet "Done when": open ONE PR from the project branch to `development` with `gh pr create --base development`.
     Title = Conventional Commit summarising the project; body per commit skill with `Fixes MAG-…` for every issue. Request review from the lead (backend → Jakub, frontend → Hubert, cross-area → both).
   - Do not merge yourself; the lead merges (merge commit) after CI is green.

Start with steps 1 and 2 now and report back briefly.
```
