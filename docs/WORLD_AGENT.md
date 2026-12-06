# World and agent interface

## World
Two directory-like locations only: World/Home and World/Wilderness, directly linked. Home is a shared residence, relatively safe, with storage/rest; Wilderness offers finite food, wood and stones, exploration and lower rest efficiency. No coordinate maps. No fixed story. A stone can be worthless economically but valuable to an individual. Future locations/institutions are not part of v0.1.

## Shared action interface
Human client and AI agent receive the same observation schema and submit the same validated actions. The AI is a player of the game, not an engine-side script with extra powers. Controller mapping is separate private server metadata. Public display never shows NPC/Player labels, AI-only thought logs, online flags, hidden luck or private memory. Players know AI participation is possible. This is a game design principle, not a guarantee that behavior or network side channels cannot reveal identity.

Observations include current location, visible items/characters, own permitted stats, inventory, available actions and recent observable events. Knowledge must come from observation, communication or private memory, not omniscient state. For a hosted version the agent calls the same authenticated gameplay endpoint as a human client; the local CLI can share a pure Python interface first. Agent may reason, plan and submit actions independently; no model access to raw save files, evaluator secrets or engine mutations. Timeouts, retry caps and wait/pass fallback are required.

## Actions
Initial minimal loop: observe, move, explore/gather, pick up/drop, eat, rest, wait, inspect, talk, give, trade/request/accept/reject. Attack/flee are deferred until the interaction loop is validated. Study/teach/cast/research are later vertical slices. Action returns success/failure, observable consequences, time and resource costs. Free-form text can be translated to valid actions but cannot create facts. Validate actor, location, inventory, consent, capacity, target, time and legal state. Use stable IDs, atomic state updates, no negative quantities, and explicit failure feedback. A character cannot simply declare friendship, wealth, mastery or reputation.

## Time
Event-based or discrete turns with shared game time and per-action duration. First prototype may use equal turns to simplify conflicts; schedule and tie-breaking deterministic under a test seed. Simultaneous actions must be validated against current state; no duplicated resources. Limit zero-time observation loops. Later render clients consume events rather than changing rules.

## Privacy and public repository
Developer test mode separated from player-facing views. Public source and local files cannot enforce secrecy from local owners; a future authoritative server stores hidden values, private agent context, canonical grimoires and controller metadata. No real secrets/API tokens/private player data committed. Keep player speech and spell text as untrusted data. Record de-identified action outcomes for reproducibility; avoid publishing hidden real-game values. No external agent tools beyond the shared game interface in the initial test.
