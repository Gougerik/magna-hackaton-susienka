# Demo script

Final presentation: **3 minutes** per team, structure given by the organizers (start – 60 s architecture – 60 s code / demo – 30 s benefit – stop).
The jury scores **solution design, implementation, innovation and presentation**. UI in **Slovak**, browser full screen, zoom 110 %.
Speaker 1 talks and shows the slides, speaker 2 drives the app and the editor; a third person keeps the time.
All numbers are for the bundled Line 2 plan with default parameters (checked in `docs/smoke-test-m3.md`).

## Before the demo (T − 15 min)

```bash
git switch main && git pull
pnpm install --frozen-lockfile && (cd apps/backend && uv sync)
ollama serve &           # copilot
ollama run qwen3:8b "ok" # warm the model up – the first answer is slow
pnpm dev
```

- [ ] http://localhost:8000/health → `"ollama": "reachable"`
- [ ] Copilot: ask *"Prečo je G4 kritický?"* now and leave the answer open – no live question in 3 minutes
- [ ] Tabs: slides, `/` (dashboard), `/amr?scenario=multi_critical`, `/copilot` (with the answer)
- [ ] Editor split view: `apps/backend/app/engine/policy.py` at `material_policy` (line 60) | `apps/backend/tests/engine/test_policy.py` at the golden test (line 28)
- [ ] Backup video on the desktop, notifications off, laptop on power

## Flow (3:00)

| Time | Part | Show | Say (key message) |
|---|---|---|---|
| 0:00–0:15 | Start – short intro | Title slide | Line 2 needs a new line-side supermarket. From the weekly production plan we compute what to store, how much, where, and when the AMR must bring it – so the line never stops. |
| 0:15–1:15 | Architecture (60 s) | Architecture slide (diagram from `docs/architecture.md`) | The original xlsx files go through an importer that normalises names and logs data issues. A pure calculation engine covers all 9 mandatory calculations: consumption by mix, lead-time demand, safety stock for 99.5 %, Min/Max in full stacks, area, AMR fleet, line-side positions, request time and priority. A week simulation in 60 s steps adds AMR requests by slack and changeover staging. FastAPI serves it to a React UI. The AI copilot runs locally (qwen3:8b, no cloud, no keys) and only chooses engine tools – every number comes from the engine, never from the model text. |
| 1:15–1:30 | Code (15 s) | Editor split: `material_policy` \| golden test | One small pure function per formula. The test compares it with values we computed by hand in Excel, without AI – an independent check. 141 backend tests, 98 % engine coverage, CI on every PR. |
| 1:30–1:45 | Demo: sizing (15 s) | `/` dashboard, Min/Max table | Per material: Min 64 / Max 192 pcs for IS2 = 3 full + 2 empty stacks; 138 positions on 104 m². |
| 1:45–2:05 | Demo: risk (20 s) | `/amr?scenario=multi_critical`, red rows on top | 60 JPH and four G materials almost empty at once: four red requests with negative slack, served in priority order. The system flags the line-stop risk the moment the stock drops. |
| 2:05–2:15 | Demo: copilot (10 s) | `/copilot`, expand "engine calls" under the prepared answer | Ask in plain Slovak; the exact numbers are in the engine calls under the answer. |
| 2:15–2:45 | Benefit (30 s) | Benefit slide | No line stop: a request is created before stock reaches the stock-out, ordered by slack. Compact layout: 104 m² instead of 255 m² for one row per material. Findings: the stack rounding, not the formula, decides the size; a 30-min changeover adds 2 h of changeovers but only 10 min to the week. Runs offline on one laptop, every parameter configurable. |
| 2:45–3:00 | Stop – short summary | Summary slide | 9 calculations, 6 mandatory scenarios + longer changeover, tested and documented with every assumption. Thank you. |

Cut first if time runs short: the copilot (2:05), then the code view (show only the test name).

## Slides (max 4)

1. **Title** – team 9, "Inteligentný logistický supermarket", one sentence of the problem.
2. **Architecture** – the overview diagram (xlsx → importer → engine → simulation → API → UI; copilot → engine tools), labels: pure engine, 60 s week simulation, local LLM, numbers only from the engine.
3. **Benefit** – four numbers: 0 stock-outs in the standard week, risk flagged by slack, 104 m² vs 255 m², 10 min cost of a 30-min changeover.
4. **Summary** – 9 calculations · 7 scenarios · 141 + 67 tests · CI · documented assumptions · no paid services.

## If something fails

| Problem | Fallback |
|---|---|
| Copilot slow (> 20 s) or offline | Say "the model is warming up", show the "engine calls" of the warm-up answer, or skip to the summary |
| Upload fails | Choose scenario **Mix change** on the simulation page – same numbers (92 positions, 65 m²) |
| App does not start / white screen | Play the backup video from the matching timestamp |
| Uploaded plan stays active | Restart the backend (`pnpm dev`) – it reloads the bundled plan |

## Likely questions

- *Why is Min always one stack?* – Lead-time demand + safety stock is ~10 pcs, one stack holds 64–299 pcs; rounding up to full stacks dominates (assumption 17).
- *How did you get the AMR fleet?* – trips/h × loop time 420 s / 3600 / 85 % utilisation, rounded up.
- *Why 99.5 %?* – required material availability from the assignment, z = 2.576.
- *What is not solved?* – concrete AMR type, sensors, ERP/WMS/MES integration (out of scope by the assignment); tier-2 distance assumed 200 m.
- *Can it take another plan?* – Yes, upload an xlsx in the same format on the dashboard: `docs/demo/demo-plan-mix.xlsx` gives 138 → 92 positions, 104 → 65 m², 8 changeovers instead of 12.
- *What if the line rate changes?* – Change JPH on the dashboard; the layout, AMR fleet and the simulation pages recalculate with it (at 200 JPH the fleet grows to 2 AMRs).
