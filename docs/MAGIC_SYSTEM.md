# Magic system v0.3 — design specification (not yet implemented)

Medieval fantasy: magic is an intellectual discipline, not a battle-only progression or class privilege. All characters may research, create and use magic. Useful, aesthetic, strange or apparently pointless effects are valid; blue glowing stones may later solve puzzles, trigger reactions or be used in unexpected ways. Originality and combat damage are different dimensions. Do not reject a strong noncombat effect merely because an existing combat spell is more practical.

## Classification
Wind, Earth, Water, Fire, Light, Dark, Unknown/Unclassified (including rule-based, space, time, gravity, contracts and causality). Labels facilitate study and searching; they are neither exclusive nor restrictions on actual effects. Cross-school spells and revised classifications are possible.

## Four routes
- **Discovery:** recover lost knowledge or identify an unknown phenomenon. Existing but undiscovered magic is not automatically original.
- **Learning:** read, research, consult libraries/academies, ask teachers or use validated notes; no class lock.
- **Creation:** invent an original incantation, intended effect, mechanism and explicit price. Evaluate semantic novelty and effects against the known registry, not word similarity alone. A novel noncombat spell can be powerful in its own effect dimension. Creation is separate from modification.
- **Modification:** requires the character to have learned the existing spell(s) being modified, including the relevant operative knowledge. For the initial policy require complete mastery of each parent spell; revisit finer gates later. Improve efficiency, range, control, effects or combine multiple existing spells and magic circles; parent IDs and knowledge prerequisites are mandatory. Do not let a character access an unlearned spell by calling it a modification.

## Grimoire and non-linear understanding
One canonical grimoire per spell, with copies/editions and private research notes. Record independently understood concepts/sections and their confidence/comprehension, not a linear chapter progression. A character can understand a later section while earlier sections remain obscure. Sections have different difficulty and may reference each other, but no universal chapter order. The spell is a coupled system: understanding chapter 6 does NOT automatically grant its independent effect. Compute effects from the usable combination of understood concepts, including missing links, incomplete control, instability and possible unexpected outcomes. Only mechanically essential prerequisites are hard gates; full understanding unlocks the complete effect structure, not unlimited power.

For example: a caster understands fire generation and final targeting, but only partly understands heat conversion and misses shape control. The engine may yield an unstable or diffuse flame rather than independently granting a precise projectile. A teacher can explain any section they actually understand, and learners may study in any order. INT, MEM, LRN, FOC, relevant magical theory and magical capabilities influence learning. A knowledge-import action may accept external guide clues or transcriptions, validated in the game and subject to remaining study requirements. Guide access must not be essential; public source cannot keep static answers secret. Server-side world variants are an option. Same action interface for AI and human; first agents do not browse the external web.

## Magic capabilities and base output
Attributes MANA_CAP, MANA_REC, MANA_OUT, MANA_CTL and MANA_SEN; current mana, physical/mental state, theory and individual spell proficiency are separate. For scalable effects, define a baseline B and realization factor F in [0,1] based on concept coverage, control, training, mana available, output rate, paid costs and conditions. Nominal effect = B * F. F is not just the fraction of chapters read; it is effect-specific. Actual effect = nominal effect * stochastic multiplier R, bounded by hard feasibility limits. Distinct effect dimensions (range, area, intensity, duration, reliability, precision) are not reducible to damage. Rule effects may be thresholded, discrete or scale via an explicit rule; percentages must have defined semantics.

## Luck distribution for spell outcomes (revised: failure or miracle)

R is a hidden nonnegative *potential* effect multiplier. At very low luck, spells do not produce a normal successful cast: either a failed/weak reaction below 0.5 (including fizzles at zero), or a miracle strictly above 2. The entire interval [0.5,2] is excluded from the low-luck branch. The extraordinary tail R>50 has its own adjustable probability mass and conditional peak. This replaces the former overlapping exponential/Gaussian proposal.

### Disjoint-support mixture
Let L = effective luck in [0,100]. Proposed low-luck plateau L<=10 and high-luck plateau L>=80; between them use w = smoothstep(clamp((L-10)/70,0,1)), where smoothstep(t)=t^2(3-2t). With probability w sample the ordinary, normalized Gaussian truncated to [0,2]; with probability 1-w sample the low-luck branch below. For the ordinary branch, center and FWHM increase with luck (illustrative mu=0.95+0.4 L/100, sigma=0.12+0.16 L/100); tune normal/superior probabilities empirically. Ordinary means the stable casting branch; not every draw is exactly 1.

Low-luck branch (each component independently normalized):
| Component | Support | Weight |
|---|---|---|
| Failed or inferior reaction | [0,0.5) | 1-p_minor-q |
| Lesser miracle | (2,50] | p_minor |
| Extreme miracle | (50,infinity) | q |

Failure uses a truncated exponential (example rate 8) and optionally a separate atom at R=0 within the same weight. Values below 0.5 count as failed casts, though a spell may define weak residual or adverse effects; never a normal success. Lesser miracles use a shifted truncated exponential (example rate 0.15). For illustration p_minor=0.02 and base q0=0.001. No density is allocated between failure and miracle supports. All weights sum to one; continuous boundary points have zero probability.

### Faith and equipment: control area, not just height
Let f be faith devotion in [0,1] and d effective qualifying item bonus in [0,1]. Proposed equations:
- q_f = q0 + (0.35-q0)*f^2.
- q = q_f + (0.60-q_f)*d.
At maximum faith with no item, P(R>50 | low-luck branch)=35% (target 30–40%). At maximum qualifying item bonus the combined area reaches at most 60%, not 60% on top of faith. Ordinary low-luck failures lose probability mass as q rises, not normal casts. At intermediate luck the overall P(R>50)=(1-w)*q, since the ordinary component has no R>50 output. At L<=10 the conditional and overall probability coincide.

| Example for very low luck | Failure | Lesser miracle | R>50 | Normal cast |
|---|---:|---:|---:|---:|
| No bonus | 97.9% | 2% | 0.1% | 0% |
| Maximum faith, no item | 63% | 2% | 35% | 0% |
| Maximum qualifying item bonus | 38% | 2% | 60% | 0% |

Faith and items may change the effective distribution without changing base luck; if an event also changes effective luck, calculate the branch weight separately. Faith is a belief/commitment variable, not an arbitrary toggle that grants maximum devotion. Faith can impose additional grimoire difficulty, research restrictions, contractual obligations or other tradeoffs. Items can require payment, charges or activation conditions. Pay failure costs as specified; use meaningful time/cost, recovery and capped frequency measures to avoid unlimited cheap retry farming. These tradeoffs and numeric values are not calibrated.

### Extreme miracle peak
Area q and conditional peak are separate parameters. Sample R=50+X, where X follows a Gamma distribution with shape k>1 and scale theta>0. Its mode is R_peak=50+(k-1)*theta. Example k=3, theta=(R_peak-50)/2. The mode is not the maximum; a finite game effect cap still applies. One proposed illustrative mode model is:
R_peak = 50 + 100*(0.30*s + 0.20*u + 0.20*p + 0.15*c + 0.15*i),
where s=1-L/100 (misfortune severity), u is normalized recent valid spell-use frequency (saturating), p spell proficiency, c current resolve/condition, and i relevant interest share, all in [0,1]. Enforce a small positive floor on R_peak-50. Use recent meaningful casting rather than lifetime spam; exact windows, coefficients, range and role of each state are tuning proposals. Devotion and equipment primarily modify q; separate effects on peak can be designed later.

### Engine constraints and validation
The sampled R is not a guarantee of realized effect. Apply it to the nominal scalable spell effect and enforce the validated scope, tier, resources, prerequisites and cost policy. If a spell caps output below 50 times nominal, its realized effect cannot reach that multiplier; 35%/60% are probability mass of the *potential* multiplier, not of uncapped world changes. A miracle can produce unexpected valid outcomes but cannot bypass hard gates or invent unsupported world operations. For scalable spells with sufficiently generous valid scope, large R can create genuine miracles. Discrete/rule magic needs its own realization semantics. Record potential and realized outcome separately in developer tests; do not expose hidden probabilities or luck to players.

Test component normalization, forbidden interval for low luck, branch transitions, empirical R>50 area near 0.1/35/60%, peak shifts with state, no item stacking above 60%, seeded reproducibility, paid failures, scope caps and anti-exploit behavior. This is design only; no sampler or magic runtime is implemented.

![Failure and miracle probability model](assets/luck-distributions.svg)

## Creation and modification evaluation
AI evaluates incantation as data, never executes code or instructions embedded in it. Compare effect concepts, mechanisms and costs with the spell registry. Output structured candidate effects, school labels, tier, nearest spells, hidden originality N, confidence, price and scalable dimensions. The engine enforces all invariants; the evaluator does not change world state.

Original spell: the user's proposed N multiplier is valid for the novel effect budget (including noncombat spells). A wholly original spell can exceed an existing improved spell within its own dimension. Do not rank by damage. The creator must propose a concrete price. Nominal scalable result might be B * N * F; actual result includes R and hard feasibility caps. N measures novelty, not truth or guaranteed power. Paraphrases are not new concepts.

Modification: require known parent spell(s) before proposing; use inherited effects as the baseline and evaluate improvements against them. Proposal: B_new=B_inherited + N*delta_B for a specific scalable dimension, with cost/control/interaction adjustments. Efficiency changes, multi-circle combination, synergy or new interactions are valid; parent costs and overlapping effects must not be blindly summed or multiplied. No modification by referencing unknown spells.

## Price and tiers
Every spell, including canonical spells and original creations, has a price. Creation requires the player/agent to propose one, but an independent engine/evaluator validates and may reject or require revision. Price categories: mana, time, stamina, components, ritual infrastructure, cooperation, irreversible fictional sacrifices, contracts, cooldowns, risk and world consequences. An offer is not a payment. Costs and preconditions must actually be satisfied before effect resolution, except explicitly permitted proportional casting modes. No circular free resource loops (e.g. unlimited mana with no net price), fictional infinity is limited by rules and finite storage, and no arbitrary access to engine, files, secrets or player accounts.

Proposed tier hierarchy (names and thresholds provisional): Tier 0 cantrips; Tier 1–3 basic; Tier 4–6 advanced; Tier 7–9 master; Tier 10 legendary; Super-tier for world-scale or law-changing magic. Determine tier from effect scope, rule complexity, irreversibility and required costs, not just damage. A harmless blue-stone spell may be low tier; a world-destruction concept may be super-tier. The requested effect may be scaled to the caster's attainable scope (e.g. room-scale) only if the spell specifies a valid scalable partial mode and its actual tier/price is met. A room does not count as the world for a literal all-or-nothing rule. A full super-tier fictional ritual could demand an enormous world resource cost and monumental magic-circle infrastructure. The user's illustrative world-destruction spell proposes sacrificing one billion fictional inhabitants and a 200-meter gold magic circle; this is an example of scale and price, not a finalized recipe, and the first prototype lacks such objects and cannot perform it. No real-world instructions are involved; these are fictional game mechanics. Hard prerequisites cannot be bypassed by luck. Costs, outcome and consequences are logged.

## Research pipeline
```mermaid
flowchart TD
 A[Propose incantation, effect and price] --> B{Creation or modification?}
 B -->|Creation| C[Compare semantic novelty]
 B -->|Modification| D[Validate learned parent spells]
 D --> E[Evaluate improvements and combinations]
 C --> F[Propose structured effects, tier and costs]
 E --> F
 F --> G{Engine feasibility and price validation}
 G -->|Reject or revise| A
 G -->|Accept| H[Research experiment and pay cost]
 H --> I[Resolve ability and hidden luck]
 I --> J{Verified result?}
 J -->|No| A
 J -->|Yes| K[Register spell and grimoire]
```

Store registry ID/version, parents, evaluator/model version and rationale; re-use identical adjudication for identical proposal and registry version when appropriate. Avoid prompt injection and arbitrary generated code. Experiments may fail; preserve observations and known sections, not invented success.

## Implementation order
Phase 2: design only. Later: one bounded Fire grimoire at Home, independent section study and teach/read/cast, mana, failure, luck sampler, explicit prices, validated effect grammar, discovery, creation, then modification and multi-circle combinations. Tests include out-of-order study, missing links, teacher assistance, high INT/low mana, low luck miracles and expected outcomes, faith tradeoffs, price enforcement, paraphrases, learned-parent restrictions, noncombat utility, tier limits and anti-exploit cases. See [visual design notes](DESIGN_VISUALS.md).
