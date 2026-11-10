# Smoke test – M1 Core calculations

Manual check of batch 1 on `development` before the `development → main` release. Run on a clean checkout; tick each line, note the result and the tester in the PR.

## Setup

```bash
git switch development && git pull
pnpm install --frozen-lockfile && (cd apps/backend && uv sync)
pnpm dev        # frontend http://localhost:5173 · API http://localhost:8000/docs
```

- [ ] `pnpm dev` starts both apps without errors (port 8000 busy → system manual, troubleshooting)
- [ ] http://localhost:8000/health → `{"status":"ok","ollama":…}` (`unreachable` is fine for M1)

## Expected values (bundled Line 2 plan, default parameters)

| Quantity | Expected |
|---|---|
| Materials in the Min/Max table | **26** (incl. `G1 (2_XX)`, `G2/Rev (2_46)`, no `… (2_34)`) |
| `IS2 (2_56)` | d = 44.5 pcs/h · LT = 420 s · LT demand ≈ 5.19 · SS ≈ 3.34 · Min **64** · Max **192** · 3 full / 2 empty |
| `OS1 (M2)` | d = 4.5 pcs/h · Min **96** · Max **288** |
| `OS1 (H2)` | d ≈ 5.83 pcs/h · Min **96** · Max **288** |
| Stacks total | **78 full + 52 empty** |
| Supermarket | **138 positions** (78 + 52 + 8 changeover) · ≈ **255 m²** (5.04 × 50.61 m) |
| AMR fleet | **1** (≈ 2.9 trips/h, loop 420 s) |
| Line side | **13 family slots + changeover zone of 8 stacks**, running `56 N2`, prepared `56 C2` |

The three material rows are the hand-calculated golden values (`docs/golden/golden_values.xlsx`, MAG-20).

## Dashboard `/`

- [ ] Min/Max table shows 26 rows with the values above; sorting and family filter work; formula tooltips appear
- [ ] KPI cards: stacks 78 / 52, area ≈ 255 m², AMR fleet 1, line side 13 + zone 8
- [ ] **JPH 200** → AMR fleet **2**, `IS2 (2_56)` d ≈ 161.8, SS ≈ 12.2 (Min stays 64 – one stack still covers it)
- [ ] **Availability 0.95** → `IS2 (2_56)` SS ≈ 2.13
- [ ] Clearing an input does not send 0 / does not spam error toasts
- [ ] **Reset** restores defaults and the values above

## Layout `/layout`

- [ ] SVG shows full (78), empty (52) and changeover (8) positions in different colours with a legend
- [ ] Hover on a position shows material, stacks, Min/Max
- [ ] Dimensions and total area match the dashboard
- [ ] Material flow: existing SM → AMR 200 m → Line-2 SM → 13 family slots + changeover zone, empty-stack return dashed, variant labels `56 N2` / `56 C2`

## General

- [ ] Language switch SK ↔ EN changes every text; choice survives reload
- [ ] Placeholder pages (Simulation, Changeover, AMR, Copilot) open without errors; unknown URL shows 404 page
- [ ] Backend stopped → friendly error/toast, no white screen

## API (Swagger `/docs`)

- [ ] `GET /api/materials?amr_delay_s=600` → `IS2 (2_56)` lead_time_s **1020**, SS ≈ 8.12
- [ ] `POST /api/plan/upload` with `7DCT_HDT - production plan weekly example.xlsx` → 200, variants `46 N2, 56 C2, 56 H2, 56 M2, 56 N2`, 16 slots, total 3300
- [ ] `POST /api/plan/upload` with a `.csv` → 400 with a readable message

## Known limitations (not M1 bugs)

- Stack rounding dominates: with 48–125 pcs per stack, Min stays one stack for every material even at much higher JPH; scenario effects show in SS, LT demand and AMR fleet. Peak-sized stocks come with the week simulation (M2).
- Supermarket layout is one row per material (long and narrow); compact arrangement planned.
- Simulation, AMR requests, changeover timeline and copilot are stubs until batch 2.
- Tier-2 distance 200 m is an assumption to clarify with the mentors.
