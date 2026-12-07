# Chapter one migration gate
The laboratory is a bounded pre-release test tool, not Chapter 1. Stop adding unrelated laboratory features after the following critical foundation is stable: real equipment and weapon profile, basic skill discovery and parallel channel resource model, clean HUD and readable attacks, player/AI combat under shared rules, load/container handling and stable key settings. Optional broad talent discovery may stay behind an explicitly unfinished feature gate instead of holding back Chapter 1.
Migration order:
1. Godot client routes to a real chapter start (not a Lab fixture); authoritative world time, actual player and NPC state, scene/door traversal, explicit save slots and no lab spell grants.
2. Village morning: movement, contextual conversation, six allocated plots, labor/food/tax/physical items, NPC schedule and asynchronous AI decisions. Dialogue drafts and physical access remain intact.
3. Hunting announcement and departure: real event conditions, villagers and warrior, confiscation and existing night transition. No forced universal death outcome or magical item ownership.
4. Night: visible hazards, the Ridgeback Hunter and human threats using authoritative spatial combat, compatible known magic, actual equipment, retreat/aid, damage and death persist. No invisible legacy scene damage.
5. Dawn at 05:00: resolve survivor outcomes and return path, maintain deaths, losses, inventory and memory; verify multiple feasible branches including death before dawn.
Acceptance: automated tests plus actual Godot end-to-end scripted inputs and screenshots for village to dawn, Windows launch and save/reload, real model/timeout isolation, measured frame and input latency. Do not label chapter complete based on Tkinter or headless world progression alone. No user download requested until these are ready or a meaningful scoped playtest is explicitly requested.

## dev.12a
First chapter controller added; real world start, contextual actions and save slot. UI integration pending. Rule-based fallback is not a live LLM; no invisible village punishment. Tests that directly advance clock are not full playthrough evidence.

## dev.12b
Godot chapter entry and contextual action panel, real world map, save/load, speed controls; smoke checks entry and save/load, not a full night replay. Village dialogue fallback explicitly marked. Full spatial human combat, weapon/armor, live model, screenshots and complete chapter survival acceptance pending.

## dev.12e
Full ordinary-command engine replay added as a gate, with death and survival expected. No direct clock/HP/position edits; verify CI result. Godot entry and save/load smoke passed on dev.12d. Full visual replay and real-model isolation still pending.

## dev.12f
Optional asynchronous local Ollama bridge added with bounded pending work and generation checks. Default basic mode and mock tests; real installed model quality and timeout isolation are still unverified. Do not claim full native playtest or release.

## dev.13b
Nine actual spell effects and basic physical techniques; first persistent non-linear knowledge study integration (three required sections per spell, provisional physical sources). No fixture grants in story. Full mastery, partial effects, magic invention/modification and true model/visual long-run acceptance remain open.

## dev.13c
Godot-side full chapter snapshot-driven command replay added with Linux rendered captures and Windows headless replay. Test-only two-tick handshake changes pacing, not rules; actual user timing/IME and true model performance still require acceptance. CI pending.
