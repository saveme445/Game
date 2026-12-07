# Magic system v0.7 — design specification (not yet implemented)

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

### Beliefs, divine faith under adversity, and equipment
Belief can concern a deity, self, work, family, ideals or knowledge. Non-divine commitments influence resolve and related skills rather than divine miracle probability. A demon contract is a distinct route; pragmatism alone does not unlock seals. See [Life Profile](LIFE_PROFILE.md).

Revised interpretation of the user's 60% faith-only ceiling: 60% of the divine probability increment (not 60 percentage points of actual probability). Let f be deity-specific devotion, a adversity-tested faith, d qualifying item bonus, all in [0,1]. The proposed model is
- Additive faith base potential H_f = 0.60*f.
- Independent adversity multiplier M_a = 1+(2/3)*a^3, in [1,5/3].
- Combined divine potential H = H_f*M_a. At full devotion and tested adversity, 0.60*(5/3)=1 exactly.
- The intrinsic q0 stays outside the faith multiplier; adversity does not create divine power without devotion.
- q_f = q0 + (0.35-q0)*H, q0=0.001.
- q = q_f + (0.60-q_f)*d.
- Overall P(R>50)=(1-w)*q.

Faith contributes additively to the base potential; adversity multiplies that contribution with cubic growth. This factorization is algebraically equivalent to v0.6, so existing probability values do not change. Keep the two components separate for future additive and multiplicative modifiers. At a=0, full devotion reaches only 60% of the divine increment (21.04% conditional probability), not the full 35%. This revises v0.5, where no adversity gave only the baseline. At f=a=1 and d=0 the divine ceiling is 35%. The item cap remains 60% combined. Full divine potential requires both devotion and tested adversity, and zero devotion gives no faith bonus regardless of adversity. At a near 1 the slope with respect to adversity can exceed the slope with respect to faith; it is not uniformly larger everywhere. The faith-only 60% interpretation is provisional and can be revised if the intended ceiling refers to another quantity.

| Very low luck, no item unless stated | Divine potential H | Extreme miracle probability |
|---|---:|---:|
| No devotion | 0% | 0.1% |
| Full devotion, no adversity | 60% | 21.04% |
| Full devotion, half adversity | 65% | 22.785% |
| Full devotion, full adversity | 100% | 35% |
| Maximum qualifying item | — | 60% |

The adversity measure must be based on prior commitment, credible independent world events, severity and later choices, not repeated prayers, engineered trivial setbacks or a UI toggle. Divine skill unlocks may require a minimum adversity threshold separately from the arithmetic. Faith obligations, research restrictions and item costs are belief/item-specific. Curse-seal fusion does not use the miracle multiplier. The calculator is not a live spell engine.

### Extreme miracle peak: 50x to 5000x
Probability area q and conditional mode R_peak are independent. Sample R=50+X, X~Gamma(k,theta) with k=3. The mode is R_peak=50+2 theta. The mode is not a sample maximum; the positive tail can extend above 5000, subject to actual spell feasibility. The requested 50–5000 range is interpreted as the range of the *mode*, not a hard upper bound on samples. The limiting mode of 50 is approximated by a small positive epsilon to preserve support R>50.

Proposed logarithmic mode model:
- s=1-L/100 (misfortune severity); u=normalized recent meaningful spell-use frequency; p=spell proficiency; c=current resolve/condition; i=relevant interest share. All are in [0,1].
- T=(0.7+0.3*s)*(0.30*u+0.30*p+0.20*c+0.20*i).
- R_peak = 50 * 100^T, with a numerical floor R_peak>=50.01.
- theta=(R_peak-50)/2.

When all four active factors are zero the peak approaches 50; at L=0 and all factors=1 it is 5000. At L=5 and all factors=1 it is approximately 4666. The log interpolation permits orders-of-magnitude growth without making mediocre preparation automatically yield thousands-fold effects. These coefficients and the mapping are proposals; alternative linear/power-law models can be compared. Frequency should saturate from meaningful paid casts, not repeated cheap attempts; proficiency tracks the spell itself, and resolve should not equal raw low HP. Faith history primarily determines area, not the peak. Separate output scale, conditional density height, and probability area.

### Engine constraints and validation
The sampled R is not a guarantee of realized effect. Apply it to the nominal scalable spell effect and enforce the validated scope, tier, resources, prerequisites and cost policy. If a spell caps output below 50 times nominal, its realized effect cannot reach that multiplier; 35%/60% are probability mass of the *potential* multiplier, not of uncapped world changes. A miracle can produce unexpected valid outcomes but cannot bypass hard gates or invent unsupported world operations. For scalable spells with sufficiently generous valid scope, large R can create genuine miracles. Discrete/rule magic needs its own realization semantics. Record potential and realized outcome separately in developer tests; do not expose hidden probabilities or luck to players.

Test component normalization, forbidden interval for low luck, branch transitions, empirical R>50 area near 0.1/35/60%, peak range 50–5000 and shifts with state, devotion without tested adversity, persistent faith during verified adversity, no item stacking above 60%, seeded reproducibility, paid failures, scope caps and anti-exploit behavior. Arithmetic previews exist in magic_model.py and Magic Lab; no sampler or magic runtime is implemented.

![Failure and miracle probability model](assets/luck-distributions.svg)

## Divine power and curse seals
Divinity is a fictional skill family associated with deity belief, sustained commitment and divine opportunities. It includes blessings, miracles and seal-opposing effects. Curse seals are an independent skill family requiring an actual demon contract and learned seal techniques; pragmatism or no belief alone does not unlock them. Divine and seal effects have symmetric 3x effectiveness when directly opposing the other's tagged effect (attack, defense, dispel, suppression, etc.), applied once to the relevant interaction, not to all general effects or recursively through composite spells. They are not elemental schools; tags may coexist with elemental spell labels. The target tag belongs to the active spell or skill effect, not the character who owns it. Example: a divine barrier with 900 durability takes 30 durability per second from a seal erosion curse whose base rate is 10/s; it breaks in 30s instead of 90s (assuming no repair or expiry). Divine purification likewise removes a seal curse at triple the applicable rate. The multiplier applies once to the relevant effect interaction, not to ordinary HP damage after barrier breakthrough or unrelated effects on the caster. A compound spell must resolve opposing and ordinary effect components separately. Conflict order, overflow and simultaneous effects need explicit engine rules; no live barrier runtime exists yet.

## Curse-seal amplification (proposal)
A caster who knows the base spell and relevant seal can explicitly choose to fuse them, paying more than the original required cost. The seal route does not use the failure-or-miracle multiplier or stack R on top of the seal multiplier. It has its own known prerequisites and controlled amplification, with ordinary casting proficiency/feasibility still relevant. For positive scalar eligible base cost C0, let r=C_paid/C0. Illustrative nonlinear multiplier A(r)=r^[ln(10)/ln(3)], with experimental domain 1<=r<=5. Thus C0=1, C_paid=3 yields 10x; 2x payment yields ~4.27x. A general spell can have a vector of costs; only explicitly designated scalable components count toward r, and all mandatory costs are still due. Zero base cost cannot be exploited as an infinite ratio. Each spell defines which effect dimensions scale; hard tier, scope, target and infrastructure rules still apply. No repeated multiplication/recursive seal fusion to create unlimited power.

The additional price includes durable character damage, separate from current HP. Provisional example for one cast: maxHP_after=maxHP_before*(1-0.05*(r-1)), so at r=3 lose 10% of current max HP. At r=1 no added injury; whether a seal can be fused at base price is an open design choice. Current HP must be clamped to the reduced maximum. Distinguish lasting injury from temporary fatigue: the injury does not disappear on rest/reload, but the character may regain capacity through training, healing, a curse-removal quest or other validated recovery; not necessarily immediate or guaranteed. Track baseline trained max HP and persistent injury separately to prevent heal/training loops. A future model needs minimum survivable caps, death semantics, cooldowns, nonlinear cost curves and individual contracts. These are fictional game mechanics. The calculator models only a single cast, never writes a save.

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


## World knowledge gate (Clausus v0.4)
Ordinary mana-based magic is taught in both states. Miracles have been recorded for generations; the birth era has no established reproducible divine skill discipline. Rare supernatural contracts are rumored or sealed in the deepest restricted archives, not publicly taught. Holy Warriors and Royal Guard are conventional military institutions. Distinguish the historical/official label "demon" from actual species: fairies, immortals, ghosts, yokai and similar beings may be labeled demons and can form species-specific contracts, but are not true Devils. Only a true Devil can offer a Devil contract; the curse-seal amplification mechanics belong to that contract route, not automatically to every species contract. Discovery of genuine divine skills and Devil contracts requires in-world evidence. Reasons for persecution remain unresolved. Do not supply author-only formulas, hidden luck, species truths or external geography to initial characters. See WORLD_SETTING.md and HIDDEN_SYSTEMS.md. This setting update does not change magic arithmetic or implement spellcasting.


## Attribute bridge and academic regions
Both countries have school districts, universities, libraries and military academies. WEST royal school district and EAST union university district teach ordinary mana magic; Centrum archaeological school district connects language, history, artifact interpretation and magical research. Education access may depend on fees, scholarships, apprenticeships, institutions and actual knowledge; not nationality or class hard locks. Historical miracles are recorded but not established divine curricula; true Devil contracts remain hidden. skill_model.py provides only a pure readiness/performance calculation experiment; it preserves hard concept and mana gates and separate intensity/precision, without performing a cast or replacing the existing stochastic miracle/seal equations. First live vertical slice remains study of a canonical ordinary fire grimoire, practice, teacher, mana cost and bounded noncombat effect.

## 2026-12-07 revision — compositional physical spell model
Supersedes the prior universal three-section gate for new composite magic. The fire-arrow design has seven independently usable spells: fire source generation, gas flow, energy transfer, magic-circle construction, amplification, concentration, deformation. Knowledge belongs to each spell; a composite additionally needs its own validated topology and operating knowledge. A constituent is not a chapter of the composite. Missing prerequisites may still allow a different valid primitive or simpler composite, never a free full effect. Physics-inspired shared state and energy bookkeeping; magic supplies explicit supernatural conversion/control axioms. Amplification requires external or mana-derived energy, compression changes density not total energy, deformation changes geometry, heat transfer requires a destination and conserves tracked energy except declared losses. No assumption that real physics allows a stable unsupported flame arrow. Other spells must be decomposed using the same method; chemistry-inspired alchemy is future scope. Existing luck, faith, creation vs modification and non-linear understanding requirements remain, subject to explicit feasibility and cost constraints.

Detailed current primitive definitions and decomposition proposals for the eight remaining existing spells: [COMPOSITIONAL_MAGIC.md](COMPOSITIONAL_MAGIC.md).
