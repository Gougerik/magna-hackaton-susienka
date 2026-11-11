# Product

## Problem

Assembly line 2 needs a line-side supermarket whose size and stock are **derived from the production plan**, not fixed in advance. Material must be at the right place, at the right time, in the right quantity – without manual planning and without line stop – even when the production mix changes and variants change over on the line.

Source: assignment in `Zadanie 6 - Inteligentný logistický supermarket/`.

## Users

- **Logistics planner** – sizes the supermarket, checks Min/Max and AMR capacity, runs what-if scenarios.
- **Shift lead / line logistics** – watches stock, time-to-stockout and open AMR requests during the week.
- **Jury / mentors** – verify calculations, data logic and feasibility.

## Features

| # | Feature | Assignment output |
|---|---|---|
| 1 | Import weekly production plan (bundled or uploaded xlsx) | data model over provided data |
| 2 | Consumption per material over time at 55 JPH | consumption calculation |
| 3 | Min, Max, safety stock, replenishment trigger per material (≥ 99.5 % availability) | Min/Max + trigger |
| 4 | Full and empty stacks per material | stack count |
| 5 | Supermarket capacity, area and generated SVG layout | capacity + visual layout |
| 6 | Material flow from supermarket to points of use | material flow view |
| 7 | Line-side slots + changeover zone, changeover timeline | line-side supply + changeover logic |
| 8 | Auto-generated, prioritised AMR transport requests; minimum AMR fleet | AMR requests + timeline |
| 9 | Week simulation with stock / time-to-stockout charts | visualisation of stock, time-to-stockout, open requests |
| 10 | Six mandatory test scenarios switchable in UI | test scenarios |
| 11 | Logistics copilot (local LLM) answering what-if questions via engine tools | AI integration (hackathon theme) |
| 12 | Assumptions, constraints, risks documented | list of assumptions |

## Demo flow

1. Open the app at `/` – Line 2 weekly plan is loaded.
2. Dashboard: Min/Max table, KPIs (stacks, area, AMR fleet), supermarket layout and material flow.
3. Change JPH or mix → stacks, area and layout update.
4. Run the week simulation: timeline, stock levels, time-to-stockout, AMR queue, changeover.
5. Switch scenarios: AMR delay, several critical materials.
6. Ask the copilot: "Why is G4 critical?", "What if 60 JPH?", "What if the AMR is 5 min late?" (it can change the line rate, availability and AMR delay; one value for the whole week).

## Out of scope

Concrete AMR hardware, sensors, ERP/WMS/MES integration, operative production control, authentication, deployment to a server (see decisions.md).
