# Apex turnaround review — 2026-12-09
Candidate SHA-256: 927bd00ec324767f92912b471ab4b82c59008d1119acb457fd9c297f2fa0eeb7.
Decision: REJECTED. No modifications to 3D v17.
Manual checklist of 18 observable design features (pass=1, partial=0.5, fail=0):
Pass (6): silver hair color; charcoal main armor; diagonal layered leather belts; torn burgundy cape color; one straight sword; no invented height.
Partial (9): asymmetrical hair silhouette; face; heavy warrior silhouette; layered gray shoulder armor; branching chest ornament; waist panels; knee guards; forearm armor; rear crest.
Fail (3): added round chest clasp/chain; cape fastening changed to one shoulder; sword guard/root shape changed.
Score 10.5/18 = 58.33% checklist fulfillment, not image similarity, and not comparable with the previous weighted subjective score. Objective IoU/landmark accuracy unavailable because source pose and camera differ. Unseen side and rear surfaces are unverified. Candidate should not be promoted. An additional image-generation output was an invalid infographic with fabricated 97.6% and model-completion claims; discarded.
Local deliverables: CLAUSUS-apex-art-baseline.zip contains immutable source, original lossless region crops, candidate, review JSON, audit result, and audit.py (hash/checklist plus optional aligned mask IoU and landmark errors). Source files not uploaded to this branch in this commit. 
Next: targeted revisions to cloak/shoulder attachment, armor silhouette, facial identity, original sword. Use original source details rather than regenerate the entire identity. Keep the A01–A10 gates.
