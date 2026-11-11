# Findings

What the calculation engine and the week simulation showed for the bundled Line 2 plan. Default parameters: 55 JPH, 99.5 % availability, 1 AMR, 200 m. Every number below can be reproduced in the app or through the API. Why the model works as it does is in [`decisions.md`](decisions.md), and the assumptions are numbered there.

## Key findings

| # | Finding | Numbers | Where to see it |
|---|---|---|---|
| 1 | **Rounding to full stacks decides the size, not the formula.** Lead-time demand + safety stock is at most 10.5 pcs, but one stack holds 64–299 pcs. Min is therefore always 1 stack and Max 3 stacks for every material. | 26 materials · 78 full + 52 empty stacks + 8 changeover positions = **138 positions** | Dashboard table, assumption 17 |
| 2 | **The set of variants drives the stack count, not their ratio.** Moving part of the mix between variants changes nothing. Dropping a variant from the plan removes its materials. | 46 N2 → 56 N2: **138 → 92 positions, 104 → 65 m², 12 → 8 changeovers** | Scenario *Mix change*, `docs/demo/demo-plan-mix.xlsx` |
| 3 | **A compact layout saves more than half of the floor area.** One block per family with two rows facing an aisle, packed close to a square. | one row per material: 5 × 51 m = 255 m² → **10.1 × 10.3 m = 104 m²** | Layout page, assumption 20 |
| 4 | **One AMR is enough with a large reserve.** The AMR fleet only grows at a much higher line rate. | 55 JPH: 2.9 trips/h, **11 % utilisation**, fleet 1 · fleet 2 from **140 JPH**, fleet 3 from 280 JPH | Dashboard JPH field, AMR fleet KPI |
| 5 | **The supply loop tolerates long AMR delays.** Dispatching by lowest slack instead of FIFO avoids the stock-out that FIFO causes at +10 min. | 0 stock-outs up to **+40 min** delay per trip · first stock-outs at +45 min | Scenario *AMR delay*, assumption 16 |
| 6 | **The real risk is several materials running low at once, not normal consumption.** The regular Min trigger always leaves a positive slack. A sudden shortage of several materials exceeds what one AMR can serve. | standard: lowest slack **3 min**, 0 stock-outs · 1 material low: 1 stock-out ≈ 28 s · 4 materials low at 60 JPH: **4 stock-outs**, served one loop (7 min) apart | Scenarios *Stock below trigger*, *Several critical materials*, AMR page |
| 7 | **The largest changeover needs an hour of preparation.** With one tier-2 vehicle, the 8-family changeover 46 N2 ↔ 56 N2 must start staging 61 min before the line stops. All 12 changeovers of the week are staged in time. | 8 × 7 min + 5 min reserve = **61 min** | Changeover page, assumption 18 |
| 8 | **A local 8B model works when it only chooses tools.** Answers take 8–15 s once thinking is switched off (was 42–68 s). The text sometimes misquotes a number, so the UI shows the exact engine results under every answer. | 6 of 6 demo questions used the right tools | Copilot page, assumption 21 |
| 9 | **Longer changeovers cost little line time in this plan.** 30 instead of 20 min per changeover adds 2 h of changeover time in the week, but the shifts have spare time, so production ends only 10 min later. Staging and preparation do not change. | 12 changeovers: 240 → 360 min, end of production +10 min, 0 stock-outs | Scenario *Longer changeover* |

## Data issues found in the inputs

Each issue is handled in `apps/backend/app/importers/` and logged, never fixed silently.

| Issue | Example | Handling |
|---|---|---|
| Inconsistent variant names | `56_H2` vs `56 H2`, `34M2` vs `34 M2` | Whitespace and `_` normalised (confirmed by mentors) |
| Inconsistent material names | `G3-5/7` vs `G3-5&7` | Normalised to `G3-5/7` |
| Families missing in the converter | `G1`, `G2/Rev` stored but not mapped | Mentors: consumed at the same ratio – added per variant number, logged where no material exists |
| Rows that are not production | `Carton NEW` packaging rows, `Inv. D3.6` rows without a variant | Mentors: exclude – dropped and logged |
| Misaligned columns | `Prevodník` sheet, columns A–D shifted | Ignored; only columns G–R are read |

## Constraints and risks

Assumptions with their reasons are numbered in [`decisions.md`](decisions.md). This section lists what the model does not cover and what could go wrong in operation.

### Constraints of the model

| Constraint | Effect | Reference |
|---|---|---|
| One line rate and one changeover time for the whole week | Changes known in advance (e.g. 60 JPH only on Tuesday) need a separate run with other parameters (API or scenario, e.g. *Longer changeover*). They cannot be set per day. | `ScenarioParams` |
| Demand is the week average while the line runs, not the peak of a shift | Peak demand gives the same stack counts, because rounding to full stacks dominates. | assumptions 9, 17 |
| σ of the lead time is assumed to be 25 % of the mean | There is no measured data. Safety stock scales linearly with it. | D18 |
| The existing supermarket is assumed to always have stock | Shortages upstream of the AMR are not modelled. | D17 |
| Regular refills of the line slots are not simulated | The point-of-use trigger is calculated, and the simulation covers the Line-2 SM and changeover moves. | assumption 22 |
| One stack per floor position | The area could shrink if stacks may be stored on top of each other. | assumption 4 |
| Line 2 only | Line 1 and a shared AMR fleet are out of scope. | D16 |
| AMR without breakdowns, charging or traffic | The 85 % planned utilisation is the only reserve. | D19 |
| A plan upload must use the bundled workbook format and lives in memory | A different layout is rejected (400). A restart reloads the bundled plan. | D15 |
| Local demo without login | One user at a time. An upload changes the plan for everybody. | D5 |
| Concrete AMR type, sensors and ERP/WMS/MES integration | Out of scope by the assignment. These are listed as next steps only. | assignment 3 |

### Operational risks

| Risk | What the model shows | Mitigation |
|---|---|---|
| Several materials run low at once | 4 materials low at 60 JPH → 4 stock-outs, one AMR loop (7 min) apart | Dispatch by lowest slack (already done). Keep a second AMR on standby for exceptions. |
| AMR breakdown or long delay with a fleet of 1 | No stock-outs up to +40 min delay per trip, first ones at +45 min | React within ~40 min. Do a manual tugger run as a fallback. |
| Tier-2 distance not confirmed | Changeover preparation of 61 min for 8 families is based on 200 m | Confirm with Magna. The parameter is configurable (`tier2_distance_m`). |
| Overstock compared with the real need | Min + safety stock need at most 10.5 pcs, but one stack holds 64–299 pcs | Smaller containers or half stacks would cut area and stock. |
| Input data quality | Inconsistent names and missing families were found in the workbooks | Importer normalises and logs, never silently. Tests cover the bundled files. |
| Copilot misquotes a number | 8B model, text not always exact | UI shows the engine results under every answer. Treat the text as an explanation only. |

## Open questions

- **Tier-2 distance:** mentors said "200 m", but it is unclear whether this is an extra hop from the Line-2 SM to the line or the same 200 m as the AMR leg. It only affects changeover preparation, not Min/Max (assumption 5).
- **Lead-time variability:** no real data, so σ_LT is assumed to be 25 % of the mean lead time (D18).
- **Stacking height:** one stack per floor position until a safe height is confirmed (assumption 4).
