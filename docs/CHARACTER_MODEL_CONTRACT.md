# CLAUSUS character model and animation contract (v10)
## User-defined direction
Keep 2D as the target visual style. The final system must preserve the quality of painted character designs and support continuously adjustable, new motions at runtime, rather than limit gameplay to previously drawn frames. Painted poses are references and correction assets, not the only allowable actions. Physics, anatomy, weapon handling and art quality are simultaneous requirements. Do not substitute debug mannequins for production art.
## Architecture
1. Production-quality layered texture assets with occluded surfaces painted, view variants and explicit weapon/hand layers. Preserve character identity and costume/material details.
2. Anatomically structured skeleton with local joint limits, dominant and auxiliary hands, finger/wrist/shoulder controls, leg contact and torso coordination. A 3D internal skeleton may be used if needed, without requiring full 3D game art.
3. Topology built for each anatomical/material region; rigid armor/weapon attachments and deformation for soft tissue/clothing. Pose-space corrective shapes and view-dependent swaps for motion and perspective not expressible by one flat texture. Do not globally shrink authored actions merely to pass a triangle-area metric.
4. Authored or licensed motion references establish timing, silhouettes and natural posture. Retargeting, constrained IK, blends, contact and procedural targets permit novel poses; evaluate beyond the source keyframes.
5. Fixed-step physical state supplies mass, inertia, force/impulse, balance, contact and action constraints. Rendering consumes authoritative outcomes; no second competing hit model. Integrate progressively with existing grid authority rather than silently replacing it.
## Gates
- Visual identity: side-by-side same-character concept and runtime images; no debug geometric substitutes.
- Physical/anatomical: joint limits in local frames, proper dominant/auxiliary grip, stable contact, appropriate collision and recovery.
- Generalization: novel target angle, reach, stride and contact not equal to any authored keyframe; continuous transitions without pre-baked video.
- Motion quality: inspect full speed and slow motion, compare actual reference poses and timing; 60 fps alone is not acceptance.
- Geometry: no unintended tears, blade bending, extreme stretching, inversions or occlusion errors.
- Retain art source provenance, reproducible tests and known limitations. Production approval requires visual review in addition to metrics.
## v10 local experiment
A single painted guard frame was used for a limited 2D mesh correction. An approximate hand/glove/blade patch receives a shared SE(2) transform, with neighboring vertices smoothly weighted by distance. 85 vertices, 160 triangles. Offline tests retained +/-10 degree target rotation for five sampled commands (including small shifts); no rigid control-point distance change beyond floating-point roundoff. Browser testing of the self-contained local HTML included novel angles -3.7 and +5.2 degrees, playback and exact reset. This does NOT implement independent finger/wrist bones, full-body IK, large-range pose changes, physics integration, separated textures or retargeting. Single-view texture cannot reveal hidden surfaces. Local prototype bundle is not yet committed here. v08/v09 are physics/debug references, not accepted production character art.
## Next acceptance milestone
Build one Apex production guard asset: separable high-quality hand, arm, armor, weapon and occluded surfaces; anatomical constraints; reach and grip correction from multiple reference poses; then test free guard adjustment and one step, one slash, and physically triggered recovery at full visual quality. Expand to remaining characters only after this gate.
