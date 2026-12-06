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

## Phase 4 local model adapter
Added agent.py, test_agent.py and optional asynchronous Ollama turns to the desktop client. The agent selects from legal actions derived solely from filtered observation, receives recent action outcomes, and uses World.act. The GUI has explicit single-turn and after-human-action modes, no background world clock. Local test profiles now have different interests. The four agent unit tests use injected fake completions; they verify interface, privacy, invalid response rejection and feedback, not actual model quality. Live Ollama and Windows GUI verification remain pending. No issue is marked complete yet. The next vertical slice is social communication and durable action/experience history; then test interest and conditioning dynamics.

Faith-only ceiling: 60% of the divine increment, not a 60% absolute probability. Full 35% divine ceiling requires f=a=1, item ceiling remains 60%. See MAGIC_SYSTEM.md v0.6.

Magic v0.7: additive faith base H_f=0.60*f and independent adversity multiplier M_a=1+(2/3)*a^3; H=H_f*M_a. Algebraically unchanged probability surface. The Magic Lab exposes both components; new component unit test added.


## Phase 4.5 — Observer and pixel-style interaction

Implemented local round-robin observer scheduler, six provisional character profiles, selectable human-controlled character, two location scenes, mouse-driven actions, start/pause/step and factual chronicle export. GUI uses the existing engine and Ollama adapter; stale asynchronous decisions are discarded. Scene sprites are illustrative, not a spatial simulation. Existing resources remain finite and the shared serial action clock remains unchanged. Session histories are not persistent. User's 17 previous tests passed; real ten-turn Ollama test succeeded. Three new observer unit tests passed locally with exact matching GitHub blobs; Windows rendering and six-agent live model execution remain to be verified. Prioritize dialogue, durable life events, separation of gathering from dropped objects, and character growth next.

## Phase 5 — Object map before full social mechanics
Added MapWorld (six local locations, unique physical object records, two unequal stones, object-specific gather/pickup/use, inventory identity, furniture inspection, save v2), pixel scene selector and doors, object selection, model choices for individual objects, and first directed gift impressions plus persisted gift events. Legacy World remains for old tests/client. Five map tests include a 500-action seeded legal-action/conservation run; GitHub Actions workflow added for Linux/Windows. Actual CI completion and new Windows GUI need verification. No full geographical map, real-time spatial movement, pathfinding, dialogue, partnership decisions, or working kitchen/bathroom yet. See WORLD_SETTING.md and BOND_SYSTEM.md. The user's 90-event prior observer log was replayed successfully against the original engine and had 14 gifts; the new map intentionally has different resources and cannot reproduce the same run.


## Revised priorities after observer playtest
The two kingdoms now share similar institutions and begin postwar reconstruction (Clausus v0.2). Six current avatars remain unchanged; twelve-adult two-settlement cast is planned. Do not extend the object list until needs, production, economy, household and social loops have defined uses. Replace purely reactive indexed action selection with bounded intent-driven proposals and declared rationale, without allowing arbitrary code or bypassing engine rules. First implement speech/request/response and durable contacts, then survival and sustainable production. Evaluate against random baseline and live Ollama; motives of past gifts are not known. Expanded relationship/behavior dimensions, new cast, world setting and proposed mechanics are design only. The prior GitHub CI result (run 47650272286) passed 25 tests on both platforms; new documentation does not demonstrate new gameplay.

## Thought network and dialogue slice
Added thought_network.py, persisted MapWorld minds, bounded attention (four memories), AI-declared focus/intent/goal/expected outcome, structured action proposals, local free-text talk, GUI thought display and chronicle export. Six new tests cover memory isolation, retrieval, speech validation, save migration and rejected proposals. Live Ollama behavior and GUI are not yet verified. World setting v0.3 uses 克勞賽斯 and two same-name claimants; hidden systems and questionnaire are design only. Six current avatars remain. Next: actual model playtest, durable contact/agreements, then survival and production. See THOUGHT_NETWORK.md and HIDDEN_SYSTEMS.md.

## v0.2 attention, grounded action and long stress tests
Time-sensitive memory, individual past_orientation, same-day priority, explicit one-day promise, grounded dynamic affordances and one retry are implemented in the pixel client. Randomized questionnaire scoring helper implemented, not yet wired to GUI. Long simulated world test uses three seeds with 3,000 synthetic decisions each; CI checks conservation, legality, recall limits and save round trips. Live-model long-run behavior remains separate. World v0.4 adds historical miracles, hidden contracts, culturally mislabeled species and knowledge transmission/inquisition design. Multiplayer architecture proposal: host world, persistent authoritative server, 1–60 human slots, character birth at server timeline join/start with exact age/start flow undecided. Separate NPC and player identities and prevent client access to private world records; networking, accounts, simultaneous scheduling and multi-player birth not implemented.

## Behavioral feedback and survival prototype
Repeated speech is accepted, and habits/behavior evidence feed character observation. Initial slow changes to ambition, conscientiousness, conditioning and honesty use narrow conditions; no automatic diagnosis, intelligence label or reputation from private intent. New pixel worlds/live_test enable HP consequences and one renewable farm plot. Project proposals are recorded but generic automated world expansion remains future work. Promise recall varies with individual reliability. Request duty pacing defaults to 70%, not a hard GPU limit. Prior 120-turn real model test had 106 accepted, 14 duplicate speech adapter errors, zero engine rejection; new live behavior not yet verified. Legacy 9000-turn stress remains regression-only with survival disabled. Birth scoring default remains half of total maximum across all questions (5*3/2=7.5), not half of one question.

## Farming capacity and scarcity conflicts
Replace singleton farm with 36-unit communal capacity and 1/3/9 batches, parallel growth. Add optional abstract resource contest, health costs, transfer conservation, private memory and recipient relationship effects. Add regression tests and pixel controls. Ownership, true concurrent scheduling and actual LLM scarcity outcomes still require development/validation.

## Clausus v0.5 regional and political design
WEST is divine-right monarchy and traditional-resource homeland; EAST is theistic constitutional government with elected divinely crowned prime minister, archaeological-resource homeland and occupation of a central plain larger than WEST's entire territory. Same public national identity and similar societies. Both develop navies across sea-wide waterways and steep mountains. See REGIONS_AND_GOVERNANCE.md for class-dependent origins, seeded pre-existing economy, batch clearing, weather, crop taxation and relief. The user verified 50 unit tests on 35fe428 and a real-model run with 127 accepted turns ending in all six deaths despite farming and harvesting; no eating occurred. Investigate behavior, observation and serial clock before interpreting personality or expanding simulation. This commit changes design docs only.


## Regional bootstrap v0.1 and skill calculations
35 macro districts: 14 WEST, 6 EAST homeland, 11 CENTRUM occupied plain, 4 divide. Four full years/16 seasonal steps aggregate prehistory with seeded weather, harvest taxes, redistribution, relief, food consumption and conservation; generates a separate initial snapshot, no LLM and no live MapWorld integration. Pure skill-model calculation and prerequisite tests added. Next: connect existing crops/stores and region-level snapshots to local simulation, replace serial clock, investigate no-eat behavior, then live study/practice/casting and institution office holders. Actual naval/election/noble systems, school scenes and multiplayer remain plans.


## Keyboard-first playable milestone
Prioritize a tangible local slice over more stand-alone design: walk_game.py and walk_scene.py give keyboard movement, adjacent interactions, portals and established crops, using existing MapWorld actions. Current visual tiles are UI-only, no per-step game time, save-position persistence or AI pathfinding. Next authoritative tile movement, actor scheduling, regional snapshot import and functional education/magic. Optional weather luck weights and breakthrough design are not a live magic/weather system. No claim of live GUI or LLM verification from headless tests.
