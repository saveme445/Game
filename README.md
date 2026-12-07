# Game — Autonomous Fantasy RPG

**公開試玩（Windows x64）**：[官網試玩與下載](https://saveme445.github.io/Game/playtest.html)。安裝檔由專用 CI 匯出、安裝測試及完整回歸後公開。無需額外安裝 Python 或 Godot。

New client direction: Godot 4.4.1. [Migration architecture](docs/GODOT_ARCHITECTURE.md). The Godot laboratory uses the real Python spatial combat core, isolated from story saves; run `run_godot_lab.ps1` with an installed Godot executable. Existing Tkinter chapter remains a legacy reference, not yet ported.

**0.11.0-alpha-dawn-dev:** run python main.py, select 第一章：黎明之前. See [first-night playtest](docs/DAWN_PLAYTEST.md). Development candidate, not a certified release.

Status: pre-alpha / phase 4 local LLM player adapter (v0.1). Live magic runtime not implemented.

## Vision
An open-ended medieval fantasy RPG where humans and autonomous AI agents play under the same world rules. AI is a player using the same action and observation interface, not a scripted NPC or a narrator that can edit the world. Character controller type must not be exposed in gameplay; players are informed that the world contains AI. No guarantee of behavioral indistinguishability.

## Initial scope
- Turn/event-based; local object map now includes house exterior, wilderness, living room, kitchen, bathroom and bedroom. No authoritative coordinate map yet.
- Home is provisionally a shared residence. Wilderness provides food, stones and wood.
- A small configurable set of characters, initially six; no mandatory story or victory condition.
- Focus on observable individual differences, autonomous behavior and interaction.
- Medieval fantasy supports cold weapons and magic, but complex combat, libraries, ruins, institutions and new locations are deferred until the core is working.
- Python core, UI independent; later ASCII and pixel-art clients can use the same world/action interface.

## Design documents
- [Character system](docs/CHARACTER_SYSTEM.md): attributes, hidden luck, conditioning, skills, interests, occupations, social identity.
- [Life Profile](docs/LIFE_PROFILE.md): longitudinal experiences, beliefs and contracts.
- [Magic system](docs/MAGIC_SYSTEM.md): schools, discovery, creation, learning, grimoires and casting.
- [World and agent interface](docs/WORLD_AGENT.md): authoritative rules, time, observations, commands and privacy.
- [Roadmap and experiments](docs/ROADMAP.md): implementation order, acceptance criteria and open decisions.

## Project principles
1. Minimal world, rich characters, equal rules for humans and agents.
2. The engine validates all actions; a model never changes canonical state directly.
3. Separate capability, skill, conditioning, interest, occupation, self-identity and other characters' beliefs.
4. Hidden values remain server-side in a hosted game. A local prototype is not a secure multiplayer deployment.
5. Record reproducible experiments; distinguish proposals from implemented behavior.
6. No API keys, credentials, private saves or personal data in the public repository.

## Development
Use GitHub Issues to track work, branches and pull requests for review, and keep design documents current. License is undecided; public visibility alone does not grant an open-source license.

## Run the local prototype
Python 3.10+; standard library only.

```sh
python game_gui.py
python -m unittest -v
```

The desktop GUI uses Tkinter (usually bundled with Windows/Anaconda Python; check `python -m tkinter` if needed). Select a test character, click action buttons or enter commands such as `move wilderness`, `gather stone`, `give food b`. The Magic Lab tab computes illustrative divine miracle probabilities and curse-seal cost curves independently of actual gameplay. The optional local Ollama adapter now enables real model turns; live magic is not implemented. The original JSON console remains available via `python game.py`.

Choose character a/b and submit a JSON action, e.g. `{"action":"move","destination":"World/Wilderness"}` or `{"action":"gather","item":"stone"}`. The local console is a developer test interface, not a multiplayer security boundary. No external API key needed.

See [visual design notes](docs/DESIGN_VISUALS.md) for the reconstructed diagrams and worked examples. Current milestone: phase 4 local agent integration; review the roadmap for remaining work.

## Optional real AI player (Phase 4)
Install Ollama from https://ollama.com/download/windows and run:

```powershell
ollama pull qwen3:4b-instruct
python game_gui.py
```

Keep Ollama running (local HTTP port 11434). In Game, select a as the human-controlled character, enter the installed model tag, then press Other character turn to let b make one decision. Enable After my action for an agent decision after each successful time-consuming human action. No autonomous background world clock; every turn advances the existing shared simulation time. The model receives only the other character's observation, recent own outcomes and a numbered legal action list, not the private save or controller state. The client validates selection and calls World.act. Failures are shown without silently substituting scripted behavior. Network requests run off the GUI thread; stale results are discarded. Two local test characters, no real authentication, no conversational action yet. The developer console exposes test controls; it is not a public player UI. 

No cloud API key is needed. The model requires local RAM/disk and may be slow on CPU. Use an installed smaller model tag if needed. Ollama runtime and desktop behavior must be verified on the user's machine. See [Agent design](docs/AGENT_SYSTEM.md).

### Slow AI turns
While the game is open, run `ollama ps` in another PowerShell to inspect processor placement. The developer log now shows load/prompt/generate/wall seconds and prompt/output token counts. First turns may load weights. Try `ollama pull qwen2.5:1.5b-instruct`, then enter that exact model tag in the GUI. This is an optional smaller-model experiment, not a guaranteed speed improvement. Uncheck After my action to test manual actions separately. No live benchmark has been performed in the development environment.


## Phase 4.5 — Living World (pixel client)

Run `python pixel_game.py` for the new Chinese-language two-scene pixel-style client. The original `python game_gui.py` retains the developer text and Magic Lab tabs. The pixel client starts paused, with six provisional characters and Observer control. Click 開始 to let all six characters use the installed Ollama model; 暫停 stops new turns and discards any in-flight result; 單步 requests one AI decision. Choose a–f in the control selector to take over that character, then start the remaining AI characters again if desired. Click a sprite to inspect its own state, and use action buttons and item/recipient selectors to play. Speed changes the delay between turns, not the engine's game-time rules or inference speed. Scenes show location membership, not authoritative coordinates. No real pathfinding, dialogue, combat, spellcasting, or continuous concurrent game clock yet.

World chronicle records actual applied/failed actions, time and developer-only control source. 匯出故事 exports a local Markdown chronicle with source tags, not invented dialogue or thoughts. Save/load uses the existing private world JSON; controller history and chronicle are session-only and must be exported separately. All AI activity requires the app and Ollama to remain running. No server or offline simulation is implemented. This is a developer observer, not a player-facing hidden-information boundary. If a model fails, the observer pauses without replacing its choice with scripted behavior.

Validation: user confirmed 17 existing tests and ten real Ollama turns with Qwen3 4B fully on RTX 4060; first turn 3.306 s, subsequent nine average 0.378 s. An engine replay mixed the ten actual logged AI actions with five explicitly selected player test commands, all successful. See docs/PLAYTEST_01.md. Three new observer unit tests passed locally (exact GitHub blobs verified); Windows GUI and six-agent live Ollama integration still require user-side verification.

## Phase 5 local map and first bonds
Run `python pixel_game.py`. In Observer mode select any scene or click its doors to inspect it; when you take over a character, click the house/door or choose an adjacent destination to move. Click an individual object, then Gather (natural resource), Pick up (dropped item), Inspect, or Use (bed/sofa). The wilderness starts with two separately sized stones, 12 food and 12 wood. Items preserve IDs and sizes through transfer and drop; no fake quantity icons. Four indoor locations include inspectable furniture; cooking, hygiene and storage functionality are not yet implemented. The pixel client uses version 2 private saves; old version 1 saves must use the original text GUI (no migration implemented). Gifts now record subjective recipient affinity and persistent gift events; no friendship/romantic/family role transitions yet. See [world setting](docs/WORLD_SETTING.md) and [bonds](docs/BOND_SYSTEM.md). Country names and background are provisional, only the tiny starter area is playable. GitHub Actions workflow runs bounded Linux/Windows regression tests (no real Ollama inference); see Actions for actual results.


## Current design direction
See [Clausus setting v0.2](docs/WORLD_SETTING.md), [intent-driven agents](docs/AGENT_INTENT.md), [core gameplay systems](docs/GAMEPLAY_SYSTEMS.md), [initial cast](docs/INITIAL_CAST.md), and [expanded bonds](docs/BOND_SYSTEM.md). These specifications supersede earlier country lore and define the next implementation priorities; the current executable still has six reactive agents and the existing local map. Public docs contain author spoilers and must not be supplied as character knowledge.

## Thought Network v0.1
Run `python pixel_game.py` as before. Enable 顯示思緒 to see AI-declared focus, intent and goal. 人物資料／思考網 shows the selected character's private memory archive in developer mode. Select a controlled character and a nearby interaction target, then 自由交談 to enter speech. The observer now uses structured proposals and four recalled experiences per turn, with a longer response budget; live latency may increase. Saves v2 retain minds; older v2 saves start with empty minds. Exported chronicles include private declarations, not proof of causal motives. The original `game_gui.py` and numbered adapter remain available. See [Thought Network](docs/THOUGHT_NETWORK.md), [Clausus v0.3](docs/WORLD_SETTING.md), and [hidden systems](docs/HIDDEN_SYSTEMS.md). Same-name countries, questionnaire, cross-border trade and supernatural discoveries are not implemented.

## Grounded thought network v0.2
Update and run pixel_game.py. Dynamic affordances use real IDs, free dialogue and one-day promises, with a single retry for duplicate speech or malformed model output. Memory priorities now account for current needs, individual past orientation, age, same day and promise deadlines. Long synthetic stress: `python stress_test.py --turns 3000 --seeds 42 123 2026`; CI runs this on Ubuntu. Synthetic controllers do not test real language-model behavior. The scoring helper origin_assignment.py is not wired to character creation. Multiplayer and knowledge propagation remain design-only.

## Behavior and survival experiment
New pixel worlds and live_test.py enable survival: starvation at capped hunger reduces HP by 2 per game hour, death prevents acting, and low-hunger rest permits gradual recovery. Farm at the house exterior to create one renewable plot, wait 480 game minutes, then harvest 4 food (30 min, stamina 8). Initial planting costs 60 min, stamina 8; no seed inventory yet. Project proposals are logged for later review, not automatic arbitrary object generation. Old saves retain their survival flag; existing v2 saves without it default to legacy mode. Repetitive dialogue is accepted as character behavior, not retried. Behavioral indicators, modest attribute changes and subjective reactions are experimental. Failed eating never increases body mass. Private declarations alone are not public evidence. Default GAME_GPU_DUTY=0.70 adds cooldown after each local model request; it is a request-duty target, not a GPU utilization or VRAM limit. PowerShell: `$env:GAME_GPU_DUTY="0.65"` before launching. No claim of hard 80% GPU cap. See docs/BEHAVIOR_SURVIVAL.md.

## Farm and scarcity v0.2
New survival worlds permit up to 36 communal farm units; farm/harvest batches 1, 3, 9 with linear labor and parallel growth. Pixel client prompts for batch size and displays individual farm tiles. Optional abstract food contest uses existing characters and resources; outcomes, injuries and deaths are logged. See docs/FARM_SCARCITY.md. The old single-plot description above is superseded. Real-model emergence requires live_test.py; deterministic CI tests do not establish motivations.

## Live test reliability
Long fictional declarations are clipped to 240 characters (ellipsis marks truncation); unused speech is ignored for non-speech actions. Invalid action selections still fail and may retry once. `GAME_OLLAMA_TIMEOUT` defaults to 45 seconds (socket timeout, not a guaranteed total deadline); three consecutive transport errors stop the benchmark. `live_test.py` writes a flushed .events.jsonl journal for each completed event or technical error, plus an atomic Markdown report and .save.json world checkpoint every ten attempts and on Ctrl+C or exception. No automatic resume implemented. Use a different --output for each run to avoid overwriting prior results. Keep private saves and diagnostics local. Unit tests use mocked model responses, not a real Ollama instance. Request duty pacing is unchanged.

## Clausus v0.5 world design
See [world setting](docs/WORLD_SETTING.md) and [regions and governance](docs/REGIONS_AND_GOVERNANCE.md): same-name WEST/EAST claimants, divine-right monarchy versus elected prime minister crowned by God, traditional resources versus archaeological resources, EAST-occupied central plain, regional class opportunities, naval geography and pre-existing agricultural economy. These remain design specifications, not implemented map or political systems.


## Clausus v0.6 regional prehistory and skill bridge
Run `python region_bootstrap.py --seed 42 --years 4 --output regional_snapshot.json` for a separate aggregate 35-district prehistory snapshot (16 seasons, seeded weather and food ledger). This is not yet loaded into the pixel game. The identical-name states have asymmetric territory and constitutional systems; see docs/WORLD_SETTING.md and docs/REGIONS_AND_GOVERNANCE.md. skill_model.py is an experimental pure calculation bridge for aptitude, practice and spell readiness, not live skill progression/casting. The 50-test user run succeeded, but 127 real-model accepted actions ended with all six dead and no eating; the local agent/scheduler still needs survival integration and diagnosis, not a claim of intended starvation.


## First keyboard-playable village
Run `python walk_game.py` for a separate tile-navigation interface (no Ollama required while paused). WASD/arrows, E interact, F eat, R rest, T wait. Click the map to focus. Nine established plots at different maturity phases. Same local engine and optional observer/AI mode. Coordinates are local UI-only and reset on load; NPCs use scene-level actions. Not the regional map or multiplayer yet. See docs/PLAYABLE_SLICE.md. Regional weather prototype optionally weights seeded events by private luck via weather_model.py; real-data calibration and live weather are pending.

## Walking v0.2
`python walk_game.py` now starts NPC AI automatically (Ollama required, explicit Pause/Start). A persistent control strip, clickable action keys, door labels and contextual E prompt identify nearby interactions. Unrelated human actions no longer discard a still-feasible NPC decision. AI remains scene-level, not animated pathfinding. Weather no longer dilutes a lone resident's luck; default strength 3.0. Skill progression is deliberately slower and has strict mastery/rare-event calculation helpers, not live skill growth. The final lore is private and is not committed.

## Player client
Run `python main.py` for the clean player-facing menu and local village HUD, contextual controls, personal journal, persistent dialogue and crop feedback. Existing `walk_game.py` and `pixel_game.py` remain developer prototypes. No additional packages; Ollama needed for actual NPC dialogue/autonomy. See docs/PLAYER_CLIENT.md.

Player testing: launch `python main.py`, use 回報 to export a local ZIP and share it only if desired. No manual test commands required. Development CI runs engine tests and a GUI interaction scenario with a mock model. Native Windows IME and real Ollama behavior still require actual environment verification.

## Design navigation
See [docs/INDEX.md](docs/INDEX.md) and [docs/STATUS.md](docs/STATUS.md) for categorized settings and implementation status. Start `python main.py`. Player reports are local. Latest luck and mastery rules: [docs/LUCK_AND_MASTERY.md](docs/LUCK_AND_MASTERY.md).
