# CLAUSUS Chapter 01 — 六人小隊美術資產
![Low-resolution team preview](lineup-preview.webp)

**Status 2026-12-08:** concept/pre-production. The tiny 140×105 WebP above is an actual reduced preview, not the source. The ten original PNGs and nine extracted Apex RGBA parts are in the separately delivered local source archive, **not yet present in GitHub**. The present connector accepts text and literal base64, but has no direct local binary-file handoff. All ten original hashes are registered in manifest.json so originals can be imported and verified without accidentally substituting altered copies. Do not claim the asset migration is complete until verification succeeds.

## Folder layout
- `concepts/`: ten original PNGs, unchanged. See manifest.json for IDs, byte sizes, SHA-256, dimensions, and original filenames.
- `roster.json`: six design identities, palettes, signature weapons, first action targets.
- `rigs/apex/`: local prototype cutouts and joint manifest. Nine visible image parts; masked from original concept. No repaint of occluded surfaces, no clean model turnaround, no mesh skinning and no finalized animation. Some cutout edges retain paper, overlaps, and missing hidden surfaces.
- `tools/build_apex_parts.py`: reproducible cutout recipe.
- `rig-preview.html`: browser-based small-angle parent/child joint and weapon attachment inspection. Load rig.json plus nine PNGs from the imported rig directory.

## Import original asset archive once
Extract its art/chapter01 directory into the repository, preserving paths. All individual source PNGs are under 4 MB. Do not replace originals with the preview. Install pillow numpy opencv-python-headless; run:
```
python art/chapter01/tools/verify_sources.py
python art/chapter01/tools/build_apex_parts.py
```
Only after all ten source checks pass can the branch be called a full art archive. Open rig-preview.html and select the rig.json and nine part PNGs.

## Production order
1. Lock the six silhouettes, height chart, palettes and consistent equipment shapes. Treat generated sketch text as provisional, not canonical lore or combat numbers.
2. Produce clean front/three-quarter/side/back art at a consistent scale; remove paper, redraw hidden underarm/hip/weapon areas, separate cape, armor joints, hands, hair, facial expression, weapon grips. The rough Apex assembly is a registration test only.
3. Implement a single real sword movement test in 2D: planted feet, body twist, keyed anticipation, contact, follow-through. Use hand-drawn poses for big changes rather than rotating one illustration. No production animation until the clean base is approved. Connect sword tip trail to actual motion, then local hit sparks and recovery.
4. Apply the same asset contract to the other five characters and dragon. Reuse shared locomotion only where appropriate; each signature action must be visually distinct.
5. Integrate 6-person chapter encounter into the existing simulation, initially using independently controllable one hero and five autonomous allies. Distinguish chapter difficulty from 20-person old raid; no unapproved changes to story opening or species mechanics.
6. Capture a genuinely playable fight for promotion after gameplay, frame pacing, character readability and action quality are independently validated. No claim of completed chapter or final art yet.

## Non-goals
No Java rewrite or 3D migration at this stage. No new public playtest replacement. No overclaim of fully rigged art or published source PNGs. Existing finisher verification completed separately.
