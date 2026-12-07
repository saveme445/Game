# Current status

Current development source milestone: **Alpha 0.10-dev.3** — isolated playable [hunting trial](HUNT_TRIAL.md), using the species-specific threat policy and Character records. Dev.2 CI passed. Persistent encounter integration, inventory capacity and generic theft/transport remain unimplemented; 0.9 release unchanged. See [CHANGELOG](CHANGELOG.md).
Player client main.py; older pixel_game.py / walk_game.py for developer experiments. Local six-character village, object identity, farming, food, conflict, memories, behavior feedback, save/load, personal HUD, independent clock and local NPC navigation prototype. In-window panels and physical Windows map-key polling experimental. No verified native Windows IME result yet. GUI integration tests use mocked model; real Ollama playtests remain necessary for model quality.
Independent prototypes: 35 regions and four-year aggregate prehistory, climate/luck/residue, skill progression and magic math. These are NOT yet a unified world simulation.
Next integration: stable controls and NPC activity; authoritative shared tile/action timing; real household, class, prehistory and weather; learning/skills and first live spell; political agents, transport, exploration, multiplayer. Retain hidden luck and author secrets outside ordinary observations.
Latest local report: 40 completed model decisions all chose farm, 29 Daren paths blocked, 11 NPC and 2 player actions, no submitted speech. No raw player report uploaded to public repo. Tests must cover GUI flows and navigation; distinguish actual model behavior from mock results.

Daily life now integrated in player client: five-day crop growth, day/night, sleep/rest, visible clock speed, known-place routes and goal-sensitive ordering (not forced NPC movement). Private opt-in reports through GitHub CLI. Actual player feedback indicates model remains in one scene; tests verify legal route execution, not model spontaneity. Full interrupt/event queue remains outstanding.

Player v0.5 adds personal chat history, optional introductory quest, direct time controls, rest cancellation, exact field board and bounded model-request concurrency. Live-model reaction quality, general interaction inbox, farm seed/water/ownership, and adult NPC prehistory remain outstanding.

Village settlement v0.6: player mode economy, fixed owned plots, explicit sowing, shop, in-kind crop tax, private player house/resident lodging, three-meal hunger, abstract attack/guard and priority replan. Full household economy, weather, law and real AI response validation remain incomplete.

Estate v0.7: separate serf start with actual daily labor/rent/ration/punishment ledger, role-aware dialogue, persistent status. Institutional steward behavior is scripted and visibly attributed; true model response quality, full feudal society and long-term economic balance remain incomplete.

Branching scenario coverage: see [BRANCHING_TESTS.md](BRANCHING_TESTS.md). Player feedback retains recent events, displays world-space damage/harvest markers and labor progress; gifting is a direct player action. Delivery cursor now advances on an applied reaction, not a stale model result. Full social simulation, real LLM evaluation, animations/art pipeline, weather, magic and regional world still pending.
