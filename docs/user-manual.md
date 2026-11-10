# User manual

For the logistics planner and the jury. **Draft – each FE issue updates the section of its page** (Definition of done, AGENTS.md).

## 1. Start

Open http://localhost:5173 (how to start the app: [system-manual.md](system-manual.md)). The bundled Line 2 weekly plan is loaded automatically. Language switch (SK/EN) is in the header.

## 2. Dashboard

The dashboard shows Min/Max and safety stock per material. Its KPI cards show the number of material-family positions at the line and the changeover zone capacity separately. The critical materials card shows `—` until simulation data is available. Edit the recalculation parameters to update the results. If you leave a field blank, the dashboard keeps its last valid value and restores it when you leave the field.

## 3. Supermarket layout and material flow

Open **Layout** in the navigation. It uses the recalculation parameters set on the dashboard. The layout shows full, empty and changeover positions grouped in one block per material family (two rows facing the AMR aisles), the footprint dimensions and total area. Hover over a material position to see its stock details.

The material flow diagram shows the AMR route from the existing supermarket to the Line 2 supermarket. The dashed arrow shows the return trip with empty stacks. Each family arrow shows the short-hop distance and the planned average rate for the assigned material, calculated as pieces per hour divided by pieces per stack. Unused family slots show zero flow. The shared changeover zone shows its stack capacity. When the API supplies variant codes, the diagram labels the active gearbox variant and the variant being prepared.

## 4. Plan upload

The backend accepts `.xlsx` files in the same weekly `Plan` sheet format as the bundled workbook. Only the Line 2 block is imported. The upload result lists variants, slot and piece counts, and warnings for excluded rows or variants missing from the converter. Invalid or empty workbooks leave the current plan in place. Restarting the backend reloads the bundled plan.

## 5. Week simulation, AMR requests, changeover

_Batch 2._ Timeline, stock and time-to-stockout charts, AMR queue and priorities, changeover timeline.

## 6. Scenarios

_Batch 2._ The six mandatory scenarios and what each demonstrates.

## 7. Logistics copilot

Page **Copilot** (`/copilot`). Ask a what-if question in your own words or click one of the suggested questions ("Why is G4 critical?", "What if 60 JPH?", "What if AMR delay 5 min?"). The whole conversation is sent with every question, so follow-ups like "and with 2 AMRs?" work.

Under each answer, **"N engine calls"** expands the calculation-engine functions the copilot ran: the function name and the key numbers from its result. Those numbers come straight from the engine – trust them over numbers written in the answer text.

If the local language model (Ollama) is not running, the page shows **"Copilot is offline"**; all other pages keep working.

_Batch 3:_ answers from the real local model (until then the page uses a stub answer), limits of the 8B model.

## 8. Glossary

| Term | Meaning |
|---|---|
| Štapel (stack) | stack of baskets/trolleys with a fixed number of pieces |
| SM | supermarket – buffer storage of material |
| Min / trigger | stock level at which an AMR request is created |
| Max | stock level after replenishment |
| SS | safety stock covering lead-time variability (99.5 % availability) |
| LT | replenishment lead time (AMR transport incl. handling) |
| JPH | jobs (gearboxes) per hour |
| Changeover | switch of the line from one gearbox variant to another |
