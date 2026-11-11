# Demo script

Target: **5 minutes** live demo + questions. UI in **Slovak**, browser full screen, zoom 110 %.
Presenter drives the app, a second person watches the time and takes over if something fails.
All numbers below are for the bundled Line 2 plan with default parameters (checked in `docs/smoke-test-m2.md`).

## Before the demo (T − 15 min)

```bash
git switch main && git pull
pnpm install --frozen-lockfile && (cd apps/backend && uv sync)
ollama serve &           # copilot (M3)
ollama run qwen3:8b "ok" # warm the model up – the first answer is slow
pnpm dev
```

- [ ] http://localhost:8000/health → `"ollama": "reachable"`
- [ ] Ask the copilot one warm-up question, then reload the page (empty chat)
- [ ] Tabs open: `/` (dashboard), `docs/demo/demo-plan-mix.xlsx` ready in Finder
- [ ] Backup video on the desktop, slides open in the second window
- [ ] Notifications off, laptop on power

## Flow

| Time | Page | Do | Say (key message) |
|---|---|---|---|
| 0:00 | – | – | Problem: Line 2 needs a new line-side supermarket. From the weekly plan we compute what to store, how much, where, and when the AMR must bring it – so the line never stops. |
| 0:30 | `/` Dashboard | Point at the Min/Max table, open the formula tooltip on `IS2 (2_56)` | The plan is imported from the original xlsx. Per material: consumption by mix, lead-time demand, safety stock for 99.5 % availability, Min 64 / Max 192 pcs, 3 full + 2 empty stacks. Values checked by hand in Excel (golden values). |
| 1:00 | `/` Dashboard | Set **JPH 200** → AMR fleet 2, then **Reset** | Every parameter is configurable; the engine recalculates instantly. At 200 JPH one AMR is no longer enough. |
| 1:20 | `/layout` | Hover a G4 position, then the flow diagram | 78 full + 52 empty stacks + 8 changeover positions = 138 positions on 10 × 10 m (104 m²), one block per family, aisles for the AMR. Two-tier flow: existing SM → AMR 200 m → Line-2 SM → 13 family slots at the line. |
| 1:50 | `/simulation` | Scenario *Standard*, press **Play**, then drag the slider to Tuesday morning | The whole week simulated in 60 s steps: stock, Min trigger, AMR requests. Standard plan: 252 requests, 0 stock-outs, lowest slack 3 min. |
| 2:20 | `/changeover` | Click the first changeover `56 N2 → 56 C2` | 12 changeovers in the week. For each one: when to start preparing, which families change (OS1, OS2), stacks staged in the changeover zone before the start, old stacks taken back after. |
| 2:50 | `/simulation` → `/amr` | Scenario **Several critical materials** | 60 JPH and four G materials almost empty at once: four red requests with negative slack, served in priority order one AMR loop apart. This is where the line would stop – the system flags it the moment the stock drops and tells the AMR what to bring first. |
| 3:30 | `/` Dashboard | Upload `docs/demo/demo-plan-mix.xlsx`, open `/layout` | New plan without variant 46 N2: 138 → 92 positions, 104 → 65 m², 8 changeovers instead of 12. Finding: the stack count changes only with the set of variants, not with their ratio. |
| 4:00 | `/copilot` | Ask *"Prečo je G4 kritický?"*, expand "engine calls" | Local LLM (qwen3:8b via Ollama, no cloud, no API keys). It does not invent numbers – it calls the same engine; the numbers under the answer come straight from it. |
| 4:40 | – | – | Summary: all 9 mandatory calculations and 6 test scenarios, tested (pytest + vitest, CI), runs on one laptop. Assumptions documented in `docs/decisions.md`. |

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
