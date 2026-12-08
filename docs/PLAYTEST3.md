# CLAUSUS 離線試玩版 3.0 — 0.12.0-alpha
## Scope of this playable milestone
Integrate the already developed combat prototypes into a self-contained offline Windows x64 build, not a completed persistent RPG. Previous public release dev35 is retained until all release gates pass.
| Feature | Scope in this build |
|---|---|
| Manual and AI wilderness | 2500×2000 sparse world, species-specific attributes, patrol, pursuit, rest, resource limits, danger and escape |
| Combat | actual spatial hits, physical defense, arrows, magic and concurrent operation/combat/magic lanes; existing PvP and laboratory scenarios |
| World raids | five 20-person rosters; 12 anchors, persistent construction, real physical shield interception, 3 pulses, distance falloff for configured skills |
| Direct raid control | F12 takes over actor a (shield knight in world rosters); F12 returns to AI. WASD/aim/J/K/L/Space, manual real shield guard, AI controls other 19. The raid is a tactical laboratory with spectator visibility, not private player POV. |
| Live presentation | layered rune strokes, rotating rings, colored soft line halos, deterministic energy particles, focus markers, actual-release rings/sparks, smoothed actor position; F6 cycles three quality levels in raid |
| Replay | prior offline promotional and tactical films remain on public site, not bundled as real-time gameplay |
| Release | Windows x64 Godot + isolated embedded Python, installer and portable ZIP; existing data path retained, verify hashes |
## Visual research and choices
Godot 4.4 supports 2D glow through HDR with Forward+/Mobile and CanvasItem shaders/GPUParticles2D. Existing Windows export uses GL Compatibility; to keep hardware requirements stable, this build uses bounded layered draw primitives and adjustable particle counts rather than requiring HDR or a renderer migration. Real glow, GPU particle materials, dynamic lighting, high-resolution art and richer audio are next steps; no measured frame-rate benchmark across actual hardware yet.
References: https://docs.godotengine.org/en/4.4/tutorials/3d/environment_and_post_processing.html ; https://docs.godotengine.org/en/4.4/classes/class_gpuparticles2d.html ; https://docs.godotengine.org/en/4.4/tutorials/shaders/shader_reference/canvas_item_shader.html
## Semantics
All added live effects consume real node progress, core progress, focus and confirmed release metadata. Decorative rings do not modify the hitbox. Existing attack-cell overlay remains authoritative. Paused ritual has dimmer colors and stops active energy particles; geometry persists. Release metadata exposes actual center/time. Raid actors interpolate screen position between snapshots without changing actual positions. Core visual animation is not a full graphics pipeline replacement.
## Deferred systems (not silently declared complete)
- Persistent story-world geography, economy, shipping, item crafting, full religion/clerical progression and soul/death rules.
- Resurrection remains an unapproved design proposal; true death is unchanged.
- Replacement ritual anchor after death, multi-seed profession balance, full player-private visibility in manual raid.
- Full UI/gameplay coverage of all experimental laboratory modes and live GPU VFX migration.
## Verification
Exact candidate commit 1c29235028517184de3c24980032674a42537f65, workflow 48010972524. 331/331 Python regressions passed. Linux Godot actual-world raid render, Windows install/uninstall/portable smoke and hash validation are independent gates. Only after all succeed create release tag combat-lab-0.12-playtest3 and update public download/manifest. No public link changes before release gate.
