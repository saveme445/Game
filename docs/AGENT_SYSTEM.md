# Agent system — Phase 4

```mermaid
flowchart LR
 H[Human command or button] --> V[World.act]
 O[World.observe: filtered] --> P[LLM player: Ollama]
 P --> S[Validate numbered action]
 S --> V
 V --> O
 V --> R[Recent own action feedback]
 R --> P
```

A local model is an optional player controller, not an engine or scripted NPC. It receives the same observation data and executes the same actions as the human. The adapter supplies an enumerated action list calculated from the observation, not hidden world state. The model selects an index; arbitrary generated commands, hidden stat access, file access and external tools are unavailable. The model cannot modify world state directly. The engine remains authoritative and revalidates the action.

The GUI can request one turn from the other character or one turn after a successful time-consuming human action. HTTP inference is off the GUI thread. A decision is discarded if the world changed or the human took over that character during inference. No autonomous real-time simulation yet. Failures are explicit (no hidden heuristic replacement). Recent own action results are retained in session only, limited to six. Test controls and logs are developer-only; a real multiplayer client must hide controller metadata and filter events by observation. Both local characters may be manually controlled.

Default model: qwen3:4b-instruct via Ollama localhost:11434/api/chat. Model tag configurable in GUI; no Python packages or API key needed, but Ollama and a downloaded model are required. Tests mock model response to check constraints, not actual intelligence. No live provider test has been run here. Future: authenticated session interface, multiple concurrent agents, action scheduling, communication, durable personal memory/life profile, interest evolution, and model quality evaluation.
