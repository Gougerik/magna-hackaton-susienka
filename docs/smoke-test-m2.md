# Smoke test – M2 Simulation & AMR

Manual check of batch 2 on `development` before the `development → main` release. Run on a clean checkout; tick each line, note the result and the tester in the PR. The copilot still answers from the stub (real agent loop: M3).

## Setup

```bash
git switch development && git pull
pnpm install --frozen-lockfile && (cd apps/backend && uv sync)
pnpm dev        # frontend http://localhost:5173 · API http://localhost:8000/docs
```

- [ ] `pnpm dev` starts both apps without errors
- [ ] M1 checklist values still hold, except the supermarket area (compact layout, MAG-44)

## Expected values (bundled Line 2 plan, default parameters)

| Scenario | Positions · area | Requests | Stock-outs | Line-stop risks | Lowest slack | Notes |
|---|---|---|---|---|---|---|
| `standard` | 138 · **104 m²** (10.1 × 10.3 m) | 252 | **0** | 0 | 180 s | 12 changeovers, first `56 N2 → 56 C2`, prep 19 min before |
| `mix_change` | **92 · 65 m²** | 195 | 0 | 0 | 180 s | 46 N2 moved to 56 N2 → 8 changeovers |
| `changeover` | 138 · 104 m² | 252 | 0 | 0 | 180 s | reserve 10 min → prep 24 min before the first changeover |
| `below_trigger` | 138 · 104 m² | 253 | 1 (≈ 28 s) | **1** | −240 s | `G4 (2_56)` request priority 1, red |
| `amr_delay` | 138 · 104 m² | 252 | 0 | 0 | 480 s | +300 s per trip, AMR utilisation ≈ 0.2 |
| `multi_critical` | 138 · 104 m² | 263 | 4 | **4** | −240 s | 60 JPH; G3, G4, G5, G6 (2_56) priorities 1–4, served one loop apart |

AMR fleet is **1** in every scenario.

## Layout `/layout`

- [ ] One block per material family (two rows), changeover block separate, footprint roughly square, 104 m²
- [ ] Family labels readable (no overlap), hover still shows material details

## Simulation `/simulation`

- [ ] Standard week loads; timeline slider and **Play** move hour by hour, day + time shown
- [ ] KPI cards: stock-outs 0, lowest slack 180 s (3 min) at the end of the week
- [ ] Stock charts: three most urgent materials ticked, dashed Min line, vertical time marker; ticking a row adds a chart
- [ ] Time-to-stock-out list sorted most urgent first, below-Min rows red
- [ ] Events of the hour list changeovers, deliveries, shift changes
- [ ] Scenario select (SK/EN descriptions) switches the week; URL keeps `?scenario=<id>`
- [ ] `below_trigger` → 1 stock-out and negative slack shown red; `multi_critical` → 4

## Changeover `/changeover`

- [ ] One row per day, production bars per variant, 20 min changeover marks, prep band before each
- [ ] First changeover `56 N2 → 56 C2`: families `OS1`, `OS2`; Before / During / After filled; related AMR requests listed
- [ ] `?scenario=changeover` → prep band longer (reserve 10 min), all material in the zone before the start

## AMR `/amr`

- [ ] Requests sorted by priority; columns material, from → to, reason, created / due, slack, status
- [ ] `?scenario=multi_critical` → four red rows (G3–G6 (2_56)) on top

## Copilot `/copilot` (stub)

- [ ] Suggested question sends and shows the stub answer with "1 engine call", expandable
- [ ] No white screen when the backend is stopped

## General

- [ ] SK ↔ EN changes every new text on the simulation, changeover, AMR and copilot pages
- [ ] Unknown URL shows the 404 page
- [ ] CI green on `development`

## API (Swagger `/docs`)

- [ ] `GET /api/scenarios` → six scenarios in the order above
- [ ] `POST /api/simulate {"scenario_id":"amr_delay","params":{"jph":50}}` → `params.amr_delay_s` 300, `jph` 50
- [ ] `POST /api/simulate {"scenario_id":"nope"}` → 404
- [ ] `GET /api/supermarket?scenario_id=mix_change` → 92 positions

## Known limitations (not M2 bugs)

- Copilot answers come from a stub; real Ollama agent loop with engine tools in M3 (MAG-51).
- Tier-2 distance (200 m) still to be clarified with the mentors.
