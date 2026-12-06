# Playtest 01 — The stone collector

## Evidence and provenance
The user ran ten real Ollama turns locally, using Qwen3 4B Instruct on RTX 4060 (100% GPU). All ten actions succeeded. First elapsed 3.306 s; warm turns 0.355, 0.389, 0.369, 0.371, 0.392, 0.381, 0.385, 0.381, 0.376 s (mean 0.3777 s). The AI chose move Wilderness, six pick_up stone, three gather stone. No fresh Ollama requests were made by the assistant.

A separate deterministic engine replay used the same game.py blob (7876c4103a3dff8720c62783387b3c63bec4b144), seed 42, and interleaved the ten logged AI actions with five assistant-selected player test commands. All fifteen succeeded. AI actions are replays, not newly generated responses to the altered world.

| End minute | Source | Actor | Action |
|---:|---|---|---|
| 30 | AI replay | Beren | move Wilderness |
| 60 | test player | Alden | move Wilderness |
| 65 | AI replay | Beren | pick_up stone |
| 80 | test player | Alden | gather food |
| 85 | AI replay | Beren | pick_up stone |
| 95 | test player | Alden | give food b |
| 100 | AI replay | Beren | pick_up stone |
| 105 | AI replay | Beren | pick_up stone |
| 110 | AI replay | Beren | pick_up stone |
| 115 | AI replay | Beren | pick_up stone |
| 145 | test player | Alden | move Home |
| 160 | AI replay | Beren | gather stone |
| 175 | AI replay | Beren | gather stone |
| 190 | AI replay | Beren | gather stone |
| 250 | test player | Alden | rest |

End: Alden Home, food 1, stamina 100; Beren Wilderness, food 2 and stones 9, stamina 77; both hunger 8.3333. Wilderness food 11, stone 11, wood 12. No dialogue, feelings or relationship changes were simulated.

## Narrative (based on actual replay)
Beren left the shared home for the wilderness. Alden followed, gathering food while Beren picked up stones. After Beren collected his second stone, Alden gave him a portion of food. Beren continued collecting until he held six stones. Alden returned home. Beren gathered three more stones before Alden finished resting. The two ended the morning in different locations, with different inventories. The prose describes actions only and adds no unsupported thoughts or speech.

## Next test
Run the six-character observer mode and export the actual chronicle. The assistant can turn that log into a readable story while preserving player versus AI provenance and separating literary embellishment from simulated facts. Future tests should evaluate dialogue, remembered gifts, varied interests, resource depletion, and long-term life history.
