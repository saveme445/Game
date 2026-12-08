# dev.44 — Promotional trailer and player-facing showcase
## Creative direction
The public website is a fan-facing showcase, not a test dashboard. Six primary pages: homepage, world, combat/magic, media, news, playtest. Player copy emphasizes decisions, danger, tactics and ritual. Technical test tables, report links, and detailed system nav removed from public HTML; old URLs redirect. Existing public Windows installer remains unchanged. The old site is preserved at archive/site-engineering-dev43 (8208b13209de910b76f7d3198368f57c3a475b5f); development docs and evidence remain in code branch/CI. No paid ads have been purchased.
## Trailer
trailer_render.py reads exact recorded 10 Hz telemetry from cinematic_capture.py and selects chronological excerpts. Opening/ending title cards, local framing with dynamic zoom, tactical overview, original procedural illustrated dragon and role silhouettes, additive-energy ribbons, multiple shock fronts, sparks, bloom, color grading, vignette and synthesized dark-fantasy score. All gameplay numbers and release times come from real frames. Output native 1920x1080/60fps composition (some closeups resample the tactical raster); H.264/AAC. It is an edited promotional film, not continuous replay or real-time graphics. Decorative silhouette and lights do not change hit geometry or game state.
## Future engine transfer
1. Separate presentation event payloads from simulation. Preserve actual origin, cells, duration, damage and confirmed release/interrupt events.
2. Convert visual vocabulary into reusable Godot resources: shader-based emission/bloom, GPUParticles2D, MultiMesh/instanced sparks, ribbon and beam geometry, rune layers, camera motion, sound buses.
3. Implement scalable quality presets and profile GPU/CPU cost in 20-person fights. Keep targeting/readability layers independent from decorative particles.
4. Retain cinematic-specific scene transitions, closeups and music cues in spectator mode. Live gameplay cannot assume offline post-processing budget.
No new live rendering or gameplay changes in dev44. Full character rigs, hand-drawn backgrounds and orchestral recordings remain absent; procedural art is not a production-quality 3D asset.
## Validation
Run 48009418556: complete source 8760 ticks, 875.9 seconds, 19 survivors, 3 ritual releases, 2 cataclysm releases, victory; 327 existing regression tests passed. Site rebuild completed, 33 HTML pages including aliases. Trailer media probe/publication verified separately in CI.
