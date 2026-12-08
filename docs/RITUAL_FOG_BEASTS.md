# dev.38 — ritual choreography, soft fog and monster magic
2026-12-08. Baseline: dev37 camp revision 8cbdffed5.

## Ritual
- raid_chorus: twelve distinct caster actors, one per node. All must be present and eligible before any resource is paid. Four-second local construction, fifteen-second shared core, all must remain in place and unharmed; damage, displacement, silence or death invalidates the entire group. No mana regeneration during a channel. Participants protected from their own group release; other allies can be hit.
- raid_solo: one arcanist visits twelve anchors, pays and channels four seconds at each, then channels fifteen seconds at the core. Existing raid_long remains a two-caster sequential comparison. Node progress comes from authoritative start/due ticks; progressive circular arcs, triangles, polygon edges and radial core connections; full circle overview in the right panel. Completion is not a visual-only event.
- 19s synchronized controlled release: 5,000 -> 4,654 boss HP, friendly hit count 1. Solo 63s minimum, 103s controlled run including waiting/travel; actual engine walking in replay evidence, not autonomous combat. Autonomous group starts after three ticks and remains channeling at tick60; not proof of completion against active boss.
- Current synchronized and solo modes are dedicated lab encounters, not an arbitrary world ritual authoring tool. The full ring overview is an inset because the camera remains 30x18 tiles.

## Fog
- Existing terrain/objects remain rendered. Unobserved terrain gets a 46% slate tint, not an opaque black overlay; fade uses per-world-tile alpha and elapsed rendering time. Draw terrain and shade before visible actor/telegraph layers.
- Backend perception is unchanged: enemy sprites filtered, direction, cover, LOS and concealment still apply. No exploration-discovery memory in this revision; geometry remains known. Controlled turn test verifies the same tile exists in terrain while the hidden creature is removed and reappears when perceived.

## Monsters
- Species-dependent eye bolt (slow), seal (silence and real interruption), venom breath (periodic damage), stone shell (ordinary damage * 0.45), rage (physical species attack *1.5), rift (area slow), plus existing boss summon, traps, pounce etc.
- Paid mana and stamina, individual cooldowns, visible telegraph cells, windup, damage/movement interruption and finite duration. Actual area hit resolution does not filter friendly actors. UI displays real casting arcs and status labels.
- Enabled in wilderness survival and new ritual encounters; other old fixtures remain comparable. Prototype uses multi-actor beast adapter, not all story-world monsters. No complete status resistance or full spell research for beasts.
- Controlled rift: 28 damage to heavy warrior, seal interrupts a caster, shell reduces a 100-raw attack's resolved damage from 40 to 18. These are measured fixture results, not universal damage.

## Verification
First revision run 47991032163: 311/312 Python tests, render passed; found passive mana recovery during ritual. Fixed actual engine to prevent recovery while channeling, plus silence interruption; second run 47991327726: 312/312 Python tests passed, evidence generated. Render/publish only after passing gates. No release installer or new chapter content.
