# Smoke test – M3 (release candidate)

Run on 2026-11-11 against `development` at `5f76eca` (with #28–#33 merged) in Chrome (Claude in Chrome, SK UI, 1470 px) and through the API. Tester: Jakub (with Claude Code). Open PRs at the time: #34 point-of-use trigger, #35 constraints and risks, #36 chart fix found here.

## Setup

```bash
git switch development && git pull
pnpm install --frozen-lockfile && (cd apps/backend && uv sync)
ollama serve & ollama run qwen3:8b "ok"   # warm up the copilot
pnpm dev
```

- [x] `GET /health` → `{"status":"ok","ollama":"reachable"}`

## Expected values via API (bundled Line 2 plan, default parameters)

| Scenario | Positions · area · fleet | Requests | Stock-outs | Line-stop risks | Lowest slack | Changeovers | Result |
|---|---|---|---|---|---|---|---|
| `standard` | 138 · 104 m² · 1 | 252 | 0 | 0 | 180 s | 12 | ✅ |
| `mix_change` | 92 · 65 m² · 1 | 195 | 0 | 0 | 180 s | 8 | ✅ |
| `changeover` | 138 · 104 m² · 1 | 252 | 0 | 0 | 180 s | 12 | ✅ |
| `below_trigger` | 138 · 104 m² · 1 | 253 | 1 | 1 | −240 s | 12 | ✅ |
| `amr_delay` | 138 · 104 m² · 1 | 252 | 0 | 0 | 480 s | 12 | ✅ |
| `multi_critical` | 138 · 104 m² · 1 | 263 | 4 | 4 | −240 s | 13 (60 JPH) | ✅ |

- [x] `POST /api/simulate {"scenario_id":"nope"}` → 404
- [x] `POST /api/simulate {"params":{"jph":5}}` → 422 (was 500 before #31)

## UI

| Page | Check | Result |
|---|---|---|
| Dashboard | KPI 78 full / 52 empty, 103.82 m², AMR fleet 1, 13 line positions, changeover zone 8 stacks, critical "0 v riziku · rezerva 3 min" | ✅ |
| Dashboard | JPH 200 → AMR fleet 2; **Reset** → 55 and fleet 1 | ✅ |
| Dashboard | Upload `docs/demo/demo-plan-mix.xlsx` → toast with variants, 16 slots, 3 300 pcs and the Carton NEW / no-variant warnings; 54 / 36 stacks, 65.03 m², changeover zone 2 stacks | ✅ |
| Layout | Uploaded plan: 92 positions, 8.19 × 7.94 m, family labels | ✅ |
| Changeover | Uploaded plan: 8 changeovers; bundled plan: 12, detail CO-01 `56 N2 → 56 C2` with Before / During / After and 4 related requests | ✅ |
| Dashboard | Re-upload of the original workbook restores 78 / 52 stacks, 103.82 m² | ✅ |
| Simulation | Standard week: 0 stock-outs, lowest slack 3 min, AMR 11 %; **Play** moves the time, pause works | ✅ |
| Simulation | Scenario select → *Viac kritických materiálov*: 4 stock-outs (43 min line stop), lowest slack −4 min | ✅ |
| Simulation | Default charts show the most critical materials | ❌ showed IS1 / OS1 / OS2 → fixed in #36 (MAG-71), re-checked: G3, G5, G6 (2_56) |
| AMR | Nav keeps `?scenario=multi_critical`: 263 requests, 4 risks, G3–G6 (2_56) red on top, priorities 1–4 | ✅ |
| AMR (EN) | `?scenario=below_trigger`: 253 requests, 1 risk, G4 (2_56) −4 min, priority 1 | ✅ |
| Copilot | "Prečo je G4 kritický?" → answer in ~20 s (cold model), 2 engine calls (`get_material_policy` Min 162, `simulate_scenario` min slack −240 s) | ✅ (see limitations) |
| General | SK ↔ EN switch, unknown URL → 404 page | ✅ |

## Known limitations (not M3 bugs)

- The copilot text can use field names ("min_slack_s") or odd Slovak words. The engine calls under the answer are exact. Warm the model up before the demo, because the first answer takes ~20 s.
- The upload button moves when a long file name is shown; click it after the name appears.
- An uploaded plan stays active until the next upload or a backend restart.
