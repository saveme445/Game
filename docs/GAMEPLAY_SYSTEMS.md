# Gameplay systems before object expansion

**Alpha 0.10-dev.2 clarification:** personal movable goods have physical location/current custody and optional inscriptions, not an intrinsic legal-owner lock. An inscription is a clue, not authentication or a permission. Existing farm tenure and estate duties are separate systems. Capacity, transport and generic theft are pending.

Design around reconstruction and ordinary life, not a catalogue of scenery or combat. Each object must support a real interaction or be explicitly decorative. General action primitives combine with properties/affordances: inspect, move, take/place, use, consume, transfer, request, speak, work, study, build/repair; future actions require engine implementation. Ownership, location, time, costs, permissions, depletion and consequences are shared by human and AI.

| System | First playable loop | Needed objects/infrastructure |
|---|---|---|
| Needs and health | Find food, drink, prepare meal, sleep, recover | food, water vessel, well, stove, bed, basic medicine |
| Household and storage | Use rooms, store/retrieve possessions, share household duties | door, container, cupboard, table, chair, bed |
| Production and reconstruction | Collect materials, cultivate crop, craft/repair, rebuild dwelling | soil plots, seeds, tools, trees, timber, stone, workbench, damaged building |
| Economy and ownership | Offer trade, agree exchange, pay wage, buy food | currency, goods, market stall, ledger, contract |
| Work and time | Accept/refuse work, learn skill, complete order, rest | job notice, tools, clock/calendar, workplace |
| Social and family | Speak, ask, refuse, promise, cooperate, maintain ties | meeting space, letter, gifts, shared property, household record |
| Education and ordinary magic | Read, study, practice, teach, research | book, library shelf, desk, writing tools, grimoire, practice equipment |
| Travel and knowledge | Move between adjacent places, discover known locations, ask directions | roads, doors, signs, local maps |
| Governance and institutions | Observe rules, report disputes, hear judgments, fulfill duties | notice board, public records, council, school, guard office |
| Life history and motivation | Record consequential events and interpretations; form/change goals | event ledger, memories, commitments, no physical object required |

Later: medicine/disease, weather/seasons, resource renewal, construction, property, institutions and education deepen these loops. Combat and supernatural divinity/seals are deliberately not initial dependencies. Do not treat furniture as working until its effect is implemented. Keep postwar scarcity meaningful but provide sustainable production and recovery; do not simulate an infinite famine just because resources are finite.

## Implementation order
A. Intent + declared motivation, factual event log, private memory, free speech/request/response (no magic).
B. Survival + production: water, food, cooking, simple farming, storage and rest; sustainable finite resource cycle.
C. Ownership, work, trade, commitments, cooperation, repair; objective relationships and subjective appraisals.
D. Education, skills, research, ordinary magic, institutions, more map locations.
E. Long-term family and birth/cohort simulation, changing beliefs, discovery, combat and supernatural systems as appropriate.
Prioritize a tiny vertical slice that creates a complete life loop rather than implementing every listed object. Existing rooms and two stone fixtures stay as test assets, not the design center. Current code is not changed by this specification.
