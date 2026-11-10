---
name: commit
description: 'Use whenever creating a git commit, naming a branch, or writing a PR title/description in this repo. Defines the team-wide Conventional Commits format (types, allowed scopes, subject rules, Linear issue footer, AI co-author trailer), branch model (one Linear project = one feat/<project> branch → development via lead review + merge commit, development → main via merge commit; detailed body required on every commit) and PR conventions. Shared reference for all team members and AI tools (Claude Code, Codex, Cursor…).'
---

# Commit & PR conventions (team 9)

One format for all 4 team members and every AI agent. Commit messages and PR titles are written in **English**.

**Organizer rules (Magna hackathon) – the jury reads the git history:**
- every commit has a **detailed description** (body) – no subject-only commits;
- commit and **push regularly** (at least once per hour of work per person) – history must show continuous progress;
- no secrets, no unreviewed generated code in commits;
- the repository is also submitted as a `.zip` at the end – everything must be in git.
- History is preserved: project PRs are merged with a **merge commit** (no squash) so every commit keeps its time and message.

## 1. Commit message format

```
<type>(<scope>): <subject>

<body – REQUIRED: what changed and why, 2–6 lines>

<footer>
Refs: MAG-12
Co-Authored-By: <AI model> <noreply@…>     # only for AI-authored commits
```

### Types

| Type | Use for |
|---|---|
| `feat` | new user-visible capability (endpoint, page, calculation, tool) |
| `fix` | bug fix, wrong calculation |
| `test` | adding/changing tests only |
| `refactor` | code change without behaviour change |
| `perf` | faster, same behaviour |
| `docs` | documentation only (`docs/`, README, AGENTS.md) |
| `style` | formatting only (Prettier/ruff format) |
| `build` | dependencies, Nx/uv/pnpm config |
| `ci` | GitHub Actions |
| `chore` | anything else (gitignore, tooling) |

### Scopes (pick one; omit only for repo-wide changes)

| Scope | Area |
|---|---|
| `engine` | `apps/backend/app/engine` – calculations |
| `sim` | week simulation |
| `importer` | xlsx → CSV import, data normalisation |
| `api` | FastAPI routes, schemas, OpenAPI |
| `ai` | copilot agent loop, tools, prompts |
| `data` | `apps/backend/data` CSV / scenario JSON |
| `frontend` | app shell, routing, i18n, general FE |
| `dashboard`, `layout`, `timeline`, `amr`, `changeover`, `copilot` | FE feature pages |
| `ui` | `libs/ui` primitives |
| `queries` | `libs/queries` generated client |
| `deps`, `nx`, `ci`, `docs` | tooling / docs |

### Subject rules

- Imperative mood: "add", "fix", "compute" – not "added" / "adds".
- Lowercase first letter, no trailing period, max **72 characters** for the whole first line.
- Describe the outcome, not the file: `feat(engine): compute safety stock from lead-time variance` – not `update minmax.py`.
- One logical change per commit. Formatting-only changes go to a separate `style:` commit.

### Body (required on every commit)

- Blank line after subject, wrap at ~100 chars, 2–6 lines.
- Say **what** changed (in words, not a file list) and **why**: intent, assumption, trade-off, effect on other parts.
- Calculation changes: state the formula or assumption used. UI changes: what the user now sees.
- Mention how it was verified when not obvious (test name, manual check).

### Footer

- `Refs: MAG-12` – Linear issue (team key `MAG`). **Required on every commit** (issue = commit(s) in the project branch). Use `Fixes MAG-12, MAG-13` in the **PR description** to auto-close the issues on merge.
- Breaking API change: `!` after scope (`feat(api)!: …`) **and** `BREAKING CHANGE: <what clients must change>`; regenerate `libs/queries` in the same PR.
- AI-authored commits **must** end with a `Co-Authored-By:` trailer naming the model used.

### Examples

```
feat(engine): compute number of stacks per material

Stacks = ceil(Max / pcs_per_stack). Empty stacks = stacks in the return loop
(at least one per material plus one AMR batch).

Refs: MAG-7
```

```
fix(importer): normalise variant names with underscores

"56_H2" and "56 H2" were treated as two variants, doubling consumption.

Refs: MAG-4
```

```
test(sim): cover AMR delay scenario

Adds scenario test where AMR lead time is doubled. Asserts that requests
for high runners are created earlier and no material reaches zero stock
before its replenishment arrives.

Refs: MAG-45
```

More subjects (each still needs a body): `feat(copilot): render tool-call steps under assistant answer` · `build(deps): add recharts` · `docs: describe safety stock assumption in decisions.md` · `chore: ignore .DS_Store`

Bad: `fixed stuff` · `WIP` · `Update README.md` · `feat: Added new feature.` · `feat(engine,frontend): …` · any commit without a body

## 2. Branches

```
project branch ──PR + lead review, MERGE COMMIT──► development ──PR, MERGE COMMIT──► main
```

| Branch | Purpose | Updated by |
|---|---|---|
| `main` | stable, demo-ready; what we present | PR from `development` only, merge commit (no squash) |
| `development` | integration branch, default PR target | project PRs merged with merge commit |
| `feat/<project>` | one **Linear project** (e.g. `feat/engine`) | everyone working on the project's issues |

- **One Linear project = one branch.** The branch name is written at the top of the project description in Linear (`feat/setup`, `feat/data-import`, `feat/engine`, `feat/simulation`, `feat/ai-copilot`, `feat/frontend-foundation`, `feat/dashboard-layout`, `feat/simulation-views`, `docs/demo`). Do **not** use Linear's per-issue branch names.
- Create the project branch **from `development`** (first person to start the project): `git switch -c feat/engine origin/development && git push -u origin feat/engine`.
- **Issues = commits** in the project branch. Every commit references its issue: `Refs: MAG-23`. Move the issue to *In Progress* / *Done* in Linear yourself.
- Two people on one project branch: commit small, `git pull --rebase` before every push; never force-push a shared project branch.
- Keep the project branch fresh: `git pull --rebase origin development` (or merge `development` into it) after other projects land.
- Commit small and push often (at least hourly) – the jury reads the history.
- The project branch is deleted after merge (GitHub does it automatically); its commits stay in `development` history.
- **Never commit directly** to `development` or `main`.

## 3. Pull requests

### Project branch → `development` (lead review + merge commit)

- Open the PR when the project's "Done when" criteria in Linear are met (a draft PR earlier is fine for visibility/CI).
- **Merge commit** (squash and rebase are disabled in the repo): every branch commit lands on `development` unchanged; the merge commit gets the PR title + body. So every branch commit must follow section 1 and the PR title must be a Conventional Commit.
- **Title** = Conventional Commit summarising the project: `feat(engine): compute stock policy, stacks and supermarket area`.
- **Reviewer = master reviewer of the area**: **Lead BE (@Gougerik)** for backend projects, **Lead FE (@Fragalisious)** for frontend projects, both for cross-area projects (`feat/setup`, `feat/ai-copilot`). If the area lead is the PR author, the other lead approves. Enforced by `.github/CODEOWNERS` (code owner review required on `development`).
- **Description**:
  ```
  ## What
  <1–3 bullets>

  ## Why / assumptions
  <only if not obvious; link decisions.md section>

  ## How tested
  <commands run, golden values, screenshots for UI>

  Fixes MAG-21, MAG-22, MAG-23
  ```
  List **every** issue of the project that the PR completes – Linear closes them on merge.
- Merge only with CI green **and** approval of the lead (master reviewer) for the area.
- No "wip" / "fix typo" commits in the branch – amend or fixup them **before pushing** (never rewrite pushed shared history).
- API changed? Run `pnpm definitions` and commit the regenerated `openapi.json` + `libs/queries` in the same PR.

### `development` → `main` (release to demo)

- At milestones only: end of each time-plan phase and before the demo, when `development` is green and runs end to end.
- Title: `chore(release): <milestone>` (e.g. `chore(release): core calculations`).
- Merge method: **merge commit, never squash** – squashing here rewrites history so `development` diverges from `main` and the next release PR re-lists already-merged commits.
- Any team member may approve; smoke test (`pnpm dev`, click through demo flow) before merging.

## 4. Checklist before committing (agents and humans)

1. `git status` / `git diff --staged` – stage only files that belong to this change; never commit `.env`, `.DS_Store`, generated caches.
2. Lint + tests for touched project pass (`pnpm nx lint <project>`, `pnpm nx test <project>`).
3. GitNexus `detect_changes` reviewed (agents).
4. Message follows section 1 – type, scope from the table, imperative subject ≤ 72 chars, **detailed body**, Linear footer.
5. Do not fold someone else's unrelated staged changes into your commit.
