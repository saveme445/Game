# Roadmap and validation

## Milestone 0.1: minimal text interaction
- [x] Record design baseline (README + character, magic, world/agent and roadmap documents).
- [ ] M1 Character data + tests: all 43 base attributes, hidden luck, conditioning, skill and state, interests, job, identity, beliefs; only required mechanics active initially.
- [ ] M2 World + action engine: exactly Home and Wilderness, finite inventory/resources, move, observe, gather, eat, rest, wait; validate every transition.
- [ ] M3 Text client and shared controller interface: human input and deterministic test controller use identical observations/actions, private fields filtered.
- [ ] M4 Real model agent: structured actions via configurable model adapter; no engine state access; timeouts, failure recovery and tests.
- [ ] M5 Interaction: talk, give, request/accept/reject, trade, memory, interests, beliefs and rumors; multiple agents and human.
- [ ] M6 Magic vertical slice: one grimoire at Home, partial learning, teaching, mana, bounded casting; then discovery and novel spell evaluation.
- [ ] M7 experiments and balancing; ASCII/pixel-art client only once core works.

## Experiments
Use seeded world RNG and repeat multiple runs; model generation may not be exactly reproducible. Record model/version, initial states, inputs/actions, validation failures and outcomes. Compare otherwise matched profiles, not just heterogeneous demonstrations.
- Interest 95 vs 5 in stone collection with equal other conditions; compare time, collected stones, well-being.
- Equal work skill with different interest, duty and reward; distinguish work output and willingness.
- STR 90 vs 50 with equal END, compare equal absolute work and equal relative effort separately.
- Active martial practice vs disuse during magic study; conditioning and skill trends.
- INT/mana/control cross comparisons; partial vs full grimoire; teacher assistance.
- Hidden luck distribution and persistence; test encounter opportunities later, not exposed to clients.
- False rumors vs facts: observer beliefs may differ; legal status remains independent.
- Human/AI blinded interaction: same visible fields and permitted actions, measure invalid actions, goal completion, behavior diversity and guess accuracy.
- Magic creation: paraphrase/duplicate, cross-school composition, original but implausible effects, injection and cost exploits.

## Decisions pending
Exact formulas and rates, luck distribution (uniform draft), interest update time window and voluntary weighting, starter character values, first spell effects, external hints policy, model provider and license. Do not treat proposed numerical values as final. No third-party credentials or private saves in GitHub.

## Workflow
Issues for concrete work and acceptance criteria; small commits; new implementation work on branches and review via PR where practical. Design docs are the source of truth; update alongside changes. No assumption that unchecked milestones are implemented.

## Phase 2 prototype status
Implemented and locally verified seven unit tests: character schema, seeded creation luck and trusted event changes, interest normalization, two locations, finite resources, movement/gathering/drop/give/eat/rest/wait, observation isolation, invalid action atomicity and private JSON save/load. A developer CLI is included. All 43 attributes and 16 personality values are present, but most do not yet drive mechanics. Conditioning and interest evolution over time, multiple occupations, reputation, autonomous models, actual event schedules, real magic, economic and combat mechanics remain open. The original M1/M2 checklists are not fully satisfied; keep issues open. Initial time/costs and stamina capacity are tuning placeholders. Next: implement dynamic conditioning/interests and agent controller after reviewing this vertical slice.

New magic design: mutable hidden luck, nonlinear grimoire understanding, outcome distributions with rare miracles, faith/item modifiers and tradeoffs, separate creation/modification, explicit prices and tiers. See MAGIC_SYSTEM.md for proposed formulas and planned validation.

## Phase 3 desktop client
Added game_gui.py (Tkinter), a local desktop client using the existing World.observe/act interface, action buttons, command entry, character details, save/load and a separate Magic Lab. Added magic_model.py and four arithmetic test cases for linear divine faith, cubic tested faith, peak limits, item caps, seal cost and opposing multiplier. Existing seven world tests are retained. GUI execution on Windows and the new Python tests are pending user-side verification. Life profile, belief history, actual magic/seals, persistent injuries, and AI controllers are not implemented. Keep issues open. See LIFE_PROFILE.md and MAGIC_SYSTEM.md v0.5.
