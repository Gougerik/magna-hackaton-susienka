# User manual

For the logistics planner and the jury. **Draft – each FE issue updates the section of its page** (Definition of done, AGENTS.md).

## 1. Start

Open http://localhost:5173 (how to start the app: [system-manual.md](system-manual.md)). The bundled Line 2 weekly plan is loaded automatically. Language switch (SK/EN) is in the header.

## 2. Dashboard

The dashboard shows Min/Max and safety stock per material. Its KPI cards show the number of material-family positions at the line and the changeover zone capacity separately. The critical materials card runs the week simulation with the same parameters and shows how many materials get a line-stop risk (negative slack) and the lowest slack of the week. The Simulation, Changeover and AMR pages use the selected scenario, not these parameters. Edit the recalculation parameters to update the results. If you leave a field blank, the dashboard keeps its last valid value and restores it when you leave the field.

## 3. Supermarket layout and material flow

Open **Layout** in the navigation. It uses the recalculation parameters set on the dashboard. The layout shows full, empty and changeover positions grouped in one block per material family (two rows facing the AMR aisles), the footprint dimensions and total area. Hover over a material position to see its stock details.

The material flow diagram shows the AMR route from the existing supermarket to the Line 2 supermarket. The dashed arrow shows the return trip with empty stacks. Each family arrow shows the short-hop distance and the planned average rate for the assigned material, calculated as pieces per hour divided by pieces per stack. Unused family slots show zero flow. The shared changeover zone shows its stack capacity. When the API supplies variant codes, the diagram labels the active gearbox variant and the variant being prepared.

## 4. Plan upload

On the dashboard, choose an `.xlsx` file and select **Upload plan**. The confirmation shows the imported totals and warnings. The dashboard and layout reload their data for the new plan.

The backend accepts `.xlsx` files in the same weekly `Plan` sheet format as the bundled workbook. Only the Line 2 block is imported. The upload result lists variants, slot and piece counts, and warnings for excluded rows or variants missing from the converter. Invalid or empty workbooks leave the current plan in place. Restarting the backend reloads the bundled plan.

`docs/demo/demo-plan-mix.xlsx` is the bundled plan with variant 46 N2 produced as 56 N2 – uploading it shows the effect of a smaller variant set (138 → 92 positions, 104 → 65 m², 8 instead of 12 changeovers).

## 5. Week simulation, AMR requests, changeover

Open **AMR** to see all requests of the week, sorted by slack (lowest first, i.e. closest to a line stop). A red row marks negative slack and a risk of stopping the line. The summary above the table counts the requests and the line-stop risks. **Risks only** hides the other rows. The priority column is the rank among the requests open at the same moment. The queue on the simulation page shows only requests open at the selected time.

Open **Simulation** in the navigation. The week is simulated for the scenario chosen in the scenario select (standard plan by default, see section 6). Drag the timeline slider or press **Play** to move through the week hour by hour; the selected day and time are shown next to the button.

- **KPI cards** show the value up to the selected time (stock-outs so far, lowest request slack so far, open AMR requests, AMRs in transit) and the week total below it. Negative slack (line-stop risk) and stock-outs are shown in red.
- **Stock charts** show the stock of each ticked material over the week, its Min trigger (dashed line) and the selected time (vertical line). The three materials with the lowest time to stock-out are ticked by default.
- **Time to stock-out** lists every material at the selected time, most urgent first; stock below Min is red. "beyond the week" means the material lasts until the end of the simulated week. Tick a row to add its chart.
- **Events in this hour** lists changeovers, deliveries, stock-outs and shift changes of the selected hour. AMR request events are in the AMR queue.

Open **Changeover** to see the week as a timeline with one row per day (same scenario as the simulation). Grey bars are production slots (shade = variant, hover for quantity and time), red marks are the 20-minute changeover windows and the light red band before each one is the preparation time. Click a changeover in the timeline, or one of the buttons under it, to see its detail:

- **Before** – when preparation starts (new material requested, start − lead time − reserve) and when the new material reached the changeover zone; red if it arrives after the changeover starts.
- **During** – the changeover window, the material families that change and the reserve.
- **After** – when the old material and empty stacks were taken back, and which variant the line runs next.
- **Related AMR requests** – the requests that deliver new material and remove old material for this changeover, with their times, slack and status.

## 6. Scenarios

Pick a scenario in the scenario select on the Simulation, Changeover or AMR page. The choice is kept in the URL as `?scenario=<id>`, and the navigation keeps it when you move between these three pages. Each scenario is simulated once; switching pages shows the result at once. Each one shows one of the required test cases with the bundled plan:

| Scenario | What changes | What to look at |
| --- | --- | --- |
| Standard plan (`standard`) | defaults, 55 JPH | 0 stock-outs, lowest slack 3 min, 12 changeovers staged in time |
| Mix change (`mix_change`) | all of variant 46 N2 is produced as 56 N2 | fewer stacks and positions (138 → 92), area 104 → 65 m² |
| Changeover (`changeover`) | 10 min reserve before each changeover | longer preparation band, every stack in the changeover zone before the start |
| Stock below trigger (`below_trigger`) | G4 (2_56) at 2 % of Min when the line first needs it | priority-1 request with negative slack (red), one short stock-out |
| AMR delay (`amr_delay`) | +5 min on every AMR trip | longer lead time and larger safety stock, still 0 stock-outs |
| Several critical materials (`multi_critical`) | 60 JPH and G3–G6 (2_56) at 2 % of Min at once | four red requests served in slack order one AMR loop apart, the last ones stock out |

## 7. Logistics copilot

Page **Copilot** (`/copilot`). Ask a what-if question in your own words or click one of the suggested questions ("Why is G4 critical?", "What if 60 JPH?", "What if AMR delay 5 min?"). The whole conversation is sent with every question, so follow-ups like "and at 70 JPH?" work. The copilot can change the line rate, availability and AMR delay, not the number of AMRs.

Under each answer, **"N engine calls"** expands the calculation-engine functions the copilot ran: the function name and the key numbers from its result. Those numbers come straight from the engine – trust them over numbers written in the answer text.

If the local language model (Ollama) is not running, the page shows **"Copilot is offline"**; all other pages keep working.

Answers come from the local model (qwen3:8b) and take about 8–15 s. The answer text can occasionally misquote a number; the engine calls under it are exact.

## 8. Glossary

| Term           | Meaning                                                           |
| -------------- | ----------------------------------------------------------------- |
| Štapel (stack) | stack of baskets/trolleys with a fixed number of pieces           |
| SM             | supermarket – buffer storage of material                          |
| Min / trigger  | stock level at which an AMR request is created                    |
| Max            | stock level after replenishment                                   |
| SS             | safety stock covering lead-time variability (99.5 % availability) |
| LT             | replenishment lead time (AMR transport incl. handling)            |
| JPH            | jobs (gearboxes) per hour                                         |
| Changeover     | switch of the line from one gearbox variant to another            |
