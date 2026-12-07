# CLAUSUS compositional magic — 物理式魔法架構
2026-12-07 / dev.14a. Public design, not hidden lore. Provisional numerical model.

## Definitions
- Primitive spell: an independently executable, named magical operation with explicit input, target, output, energy/work cost, temporal and spatial scope, required knowledge, and failure conditions.
- Composite spell: a validated graph of existing spell operations (possibly composites) and a control structure. It has its own identity and operating knowledge; knowing a list of spell names does not prove a working graph.
- Magic circle: a real spell for creating a control structure. Eventually it connects typed ports and schedules dependencies; current implementation only establishes a field marker and uses a fixed certified sequence.
- Magic is fictional. Conservation-like rules, heat, flow, work, density, momentum, biological processes and chemical stoichiometry inspire a game simulation; supernatural conversion, constraints, and exceptions must be declared, not represented as known real-world phenomena.
- Different dimensions are separate: thermal energy (game units), temperature (requires heat capacity), thermal density, velocity, pressure, spatial geometry, field duration, biological state, and magical capacity. A high density does not imply high total energy.
- Targeted operations can be independently used only with compatible inputs. Transfer cannot create a source; compression cannot create matter. Each primitive may also have noncombat uses. Unknown/exceptional spell families and miracles remain possible subject to explicit supernatural rules and prior design.

## First implemented slice: fire arrow
| Primitive | Input → output | Independent application | Cost (prototype mana) |
|---|---|---|---:|
| Fire source | mana → local thermal field | warmth/light concept | 2 |
| Gas flow | gas + mana → directed flow | airflow/ventilation concept | 1 |
| Energy transfer | source heat + destination → transferred heat minus loss | move heat | 1 |
| Magic circle | substrate/control space → connection structure | independent array for future connections | 1 |
| Amplification | existing field + extra mana → additional energy | strengthen a thermal field | 2 |
| Concentration | field + work → smaller effective volume | localize effect | 1 |
| Deformation | field + work → geometry | shape a thermal field | 1 |

The current grid prototype creates an abstract visible field, not actual fire, air simulation, warming, ventilation, or ignition. Standalone energy transfer moves heat from an adjacent field to the next tile; field expiration discards retained energy as untracked environmental loss. Fixed fire-arrow sequence: fire source (4 heat) → gas flow → transfer (3 heat) → circle → amplification (7 heat) → concentration (0.5 volume) → deformation (arrow). Total mana 9; density 14 game units, not SI. Directed ray hits first target, obstruction stops it. Damage coupling is a provisional game formula, not joules converted to HP. Airflow does not yet calculate drag; geometry does not yet create a persistent projectile.

## Migration design for all eight other existing spells
Each named operation below is a candidate independent spell, not an automatic unlock. "Existing" means the current basic field prototype can represent an operation; "new" means no runtime yet. A recipe is provisional, not canon or a scientific claim.
| Existing effect | Candidate composition | Required additional primitives | Constraints and independent uses |
|---|---|---|---|
| Frost bind (霜縛) | extract heat from target → transfer to a sink → water source or existing water → phase transition → shape/adhesion → circle | heat extraction, water manipulation, phase transition, adhesion | Track heat sink, latent heat and available water; separately chill food or freeze water. Avoid equating cold with energy creation. |
| Weapon enchant (附魔) | energy source → conduction → bind to material → timed release → circle | material coupling, retention, trigger/release | Stored energy must leave when released; conductive vs insulating materials differ. Alone, material coupling could be used in a tool or lamp. |
| Ward (防護屏障) | force field → shape → momentum redirection / dissipation → threshold trigger → circle | force-field generation, impulse redirection, absorption capacity, trigger | Finite capacity, direction, area; impulse must go somewhere or invoke an explicit supernatural anchor. Could cushion falling objects. |
| Disrupt (干擾) | sense active field → identify coupling → phase offset or opposing perturbation → deliver → circle | magic sensing, phase modulation, counter-field generation | Requires a compatible field; not universal silence or a free stun. Destructive interference only applies to appropriate coherent wave-like fields. Alone, sensing discovers a field. |
| Mend (微光治癒) | sense injury → regulate local biological processes → tissue repair → supply nutrients/work → circle | biological sensing, clot regulation, tissue repair, metabolic supply | Light is an optional delivery medium, not evidence photons heal any wound. Requires viable tissue and resources; no resurrection. Independent sensing can diagnose a game injury. |
| Vigor (回息) | regulate metabolism → mobilize stored substrate → convert paid mana into usable physiological work → circle | metabolic sensing/regulation, physiological energy conversion | Stamina is an abstraction; cannot conjure nutrients or remove exhaustion without price. Distinguish short-term capacity from recovery. |
| Wind step (輕風步) | gas flow → pressure gradient → directional force → stabilize balance → circle | pressure control, impulse application, feedback control | A tailwind is not frictionlessness; terrain and traction still constrain acceleration. Standalone pressure control may operate a pump. |
| Focus (凝神) | sense mental state → regulate attention/noise → feedback stabilization → circle | cognitive sensing, attention regulation, feedback | This is a fictional mind-magic model, not a medical claim or literal application of thermodynamics to thought; finite duration and costs, no extra parallel slots by default. |

## Planned typed graph runtime
Node = spell ID + target + input/output ports + magnitude + paid mana + duration + control requirements. Validate graph acyclicity or bounded feedback, port type compatibility, conservation ledgers, causal execution order, resource budgets, spatial access and knowledge of every node before execution. Optional parallel nodes consume available attention/hands independently; graph size is not equal to simultaneous casting-channel count. Each node produces a typed field change, not arbitrary code or a narrative description. Future spell creation is a player/AI authoring operation, with experiments recorded in-world; modifying an existing spell requires its relevant operative knowledge as specified in MAGIC_SYSTEM.md. Partial learning may unlock valid subsets rather than the entire result.

## Chemistry-inspired alchemy (future, not implemented)
Data model: material identity, mass, composition, phase, temperature, purity, concentration, reaction conditions, reaction products, yield, energy ledger. Reactions are game-world rules with material balances and prerequisites. Start with benign game examples: dissolving salt, filtering impurities, crystallizing minerals, fermentation and pigment preparation. Catalysts may affect rates without magically creating material; reaction conditions and energy affect outcomes. Fictional transmutation and mana-material conversion require explicit extra laws. The goal is reusable principles, not a database of real-life recipes or a full molecular simulator.
