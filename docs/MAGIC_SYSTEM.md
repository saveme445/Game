# Magic system v0.2 — design specification (not yet implemented)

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

## Luck distribution for spell outcomes (new design)
R is a hidden nonnegative outcome multiplier. R=0 is complete failure; R<1 inferior, R≈1 normal, R>1 superior, R much greater than 1 potentially miraculous. Bound R by spell/engine scope and cost; a miracle does not remove hard prerequisites or authorize effects outside the world model.

Let ell = effective luck / 100. Illustrative initial distribution: mixture of a truncated exponential E(R; lambda) and a truncated Gaussian G(R; mu,sigma) on [0,Rmax], weighted (1-ell) and ell. A separate probability mass p_fail at zero can represent explicit fizzles. The Gaussian's center mu moves toward superior outputs and FWHM=2 sqrt(2 ln 2) sigma increases with ell; tune the parameters so typical outcomes improve, as increasing width alone does not guarantee this. The low-luck exponential has a long right tail relative to the Gaussian, giving frequent poor outcomes and rare large multipliers. Example only: lambda=3, Gaussian mu=1.25, sigma=.32, Rmax=8. Test probabilities rather than assume a desired balance. At high luck use a lower explicit failure probability; low luck must retain a nonzero miracle chance. For an extreme-tail boost introduce a bounded mixture with a slower exponential component or equivalent tail reweighting; renormalize. Faith, contracts or rare items may boost tail weight or change effective luck. They can impose research restrictions, increased interpretation difficulty, costs or obligations; this is a configurable world-specific tradeoff, not a universal penalty for all beliefs. No fixed meta path. Define explicit budgets/cooldowns to avoid retry farming; pay the defined failure costs. Exact values and distribution shape are proposals; no sampler has been added yet.

![Illustrative outcome distributions](assets/luck-distributions.svg)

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
