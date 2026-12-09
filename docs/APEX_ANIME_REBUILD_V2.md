# Apex anime rebuild v2 — isolated actual mesh jaw candidate (2026-12-09)
Recovered original v0.6 source PNG SHA-256 7608506761dd49d71252f4926c237c3e02e83b802fc9d0074ed633f1dd48ff9b from Library transfer. Reference is three-quarter concept art, not calibrated front orthography. A sharp lower face is a source feature. The v1 CC0 base remains non-Apex; no primitives substitute for the source.
Actual full VRM read with GitHub connector, pinned blob 46e8c583ce5df3b8ee167141b59ba3ad583a2687. Ran exact rebuild function in connector JS on original 18481892 bytes; produced 18483696 bytes in memory. Local filesystem export/Blender/Godot not available for this base; binary is not stored in repo. Reproduce with Node script using original source (see V1 license notes). Smooth localized lateral compression up to 10% (trial parameter, not reference-derived 3D measurement); support y=1.515–1.615, z front-facing, identity outside. Transforms normals using inverse transpose and all 39 position/normal blendshape endpoint deltas; shared accessors written once; no bones, skin weights, hair, armor, cape, weapons or body modifications. This is a genuine mesh candidate, not visually validated.

```json
{
  "vertices": 2336,
  "changed_vertices": 1789,
  "max_displacement_mm": 6.054594955988965,
  "eye_upper_displacement_mm": 0,
  "neck_lower_displacement_mm": 0,
  "morphs": 39,
  "max_morph_endpoint_error_mm": 0.000003728436281935643,
  "nondegenerate_triangles": 3168,
  "preexisting_degenerate_triangles": 0,
  "new_degenerate_triangles": 0,
  "flipped_triangles": 0,
  "min_area_ratio": 0.90511317882075,
  "max_area_ratio": 1.0791289900456844
}
```

No rendered view, head-to-hair intersection test, skin deformation review, multi-expression interpolation review or design similarity score. Triangle QA in rest pose only; y thresholds are base coordinate masks, not proof that every eye or neck triangle is protected. Next: controlled rendered front/3-quarter/profile comparison before further face edits; source-specific asymmetric silver hair geometry/material, then armor and fixed dual-shoulder cloak. R04 weighted 95% gate remains; no game integration or release. Do not show this candidate as finished.
