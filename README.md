# Game — Autonomous Fantasy RPG

Status: pre-alpha / phase 3 local text desktop client (v0.1). No real AI or magic runtime yet.

## Vision
An open-ended medieval fantasy RPG where humans and autonomous AI agents play under the same world rules. AI is a player using the same action and observation interface, not a scripted NPC or a narrator that can edit the world. Character controller type must not be exposed in gameplay; players are informed that the world contains AI. No guarantee of behavioral indistinguishability.

## Initial scope
- Text-only, turn/event-based; two locations: `World/Home` and `World/Wilderness`. No coordinate map.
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

The desktop GUI uses Tkinter (usually bundled with Windows/Anaconda Python; check `python -m tkinter` if needed). Select a test character, click action buttons or enter commands such as `move wilderness`, `gather stone`, `give food b`. The Magic Lab tab computes illustrative divine miracle probabilities and curse-seal cost curves independently of actual gameplay. No model API or live magic engine is connected. The original JSON console remains available via `python game.py`.

Choose character a/b and submit a JSON action, e.g. `{"action":"move","destination":"World/Wilderness"}` or `{"action":"gather","item":"stone"}`. The local console is a developer test interface, not a multiplayer security boundary. No external API key needed.

See [visual design notes](docs/DESIGN_VISUALS.md) for the reconstructed diagrams and worked examples. Current milestone: phase 3 GUI prototype and design revisions; review the roadmap for remaining work.
