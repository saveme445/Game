# Magic system — design baseline

Medieval fantasy: cold weapons and learnable magic coexist. Magic is an intellectual discipline, not an automatic class privilege. Every character can attempt study, discovery or creation with the same rules.

## Taxonomy
Wind, Earth, Water, Fire, Light, Dark, and Unknown/Unclassified (e.g. rule-based magic). Schools are labels for study/search, not exclusive physics: a spell can have multiple labels and cross-school effects. A spell's effects are defined independently of its school. No school is inherently stronger. Unknown is a real classification for effects not yet understood.

## Three routes
- Discovery: recover a lost grimoire or observations (e.g. ruins in later worlds), reconstruct forgotten magic. Existing but undiscovered knowledge is not necessarily original.
- Creation: propose a new incantation and intended effect, experiment, refine and establish a new spell; AI and humans use the same submission interface.
- Learning: study books or seek instruction. Library/academy/teacher are future institutions; first prototype may have one grimoire at Home without adding a map node.

## Grimoire model
One spell corresponds to one canonical grimoire (copies and editions can exist). A spell has stable ID/version, canonical sections/requirements, incantation, effect specification, study difficulty, costs and provenance. Each character owns or accesses a copy and has private section-level understanding, notes and casting proficiency. Reading requires time and relevant INT, MEM, LRN, FOC and magical theory/control; difficult sections can fail or remain partially understood. Teachers can explain known sections; no automatic copying of unlearned knowledge. Study can be resumed.
Full interpretation unlocks the complete effect specification, not unlimited power: output is limited by mana, control, output rate and execution proficiency. Partial interpretation may enable a weaker or incomplete variant only when its prerequisites are understood; otherwise casting is unavailable. The engine enforces section dependencies. A teacher or shared guide can aid interpretation but does not bypass stamina/time, actual understanding, resources or casting prerequisites.

## External guides
Allow manually supplied clues/transcriptions from a guide as in-world notes; validate against canonical sections and require a study attempt. Same import action for human and agent; no arbitrary direct write to mastery. External sharing is optional, not necessary to play. A public repo or shared seed cannot keep static answers truly secret; use server-side per-world variants later if spoiler resistance is desired. No external web browsing for agents in the first prototype; only explicitly supplied in-game information. Decide later whether external imports are allowed in competitive worlds.

## Creation pipeline (proposal)
1. Submit full incantation and optionally intended outcome, mechanism, conditions and target; both humans and agents have same interface.
2. AI evaluator compares semantic mechanisms and effects with the registry (not mere wording); propose effect, school tags, novelty score N in [0,1], costs, limitations, confidence and references to closest spells.
3. Independent rules validate bounded structured effects, prerequisites, resource conservation, target validity and interaction rules. Never execute model-generated code. Treat incantations as data, not instructions. Uncertain proposals require experiments or review. Reject arbitrary omnipotence/engine bypass.
4. Derive prototype and test it using time, mana, research skill and materials. Persist accepted canonical effect/version and evaluator rationale in developer-only records. Same proposal in the same registry version should reuse the adjudication; audit and recalibrate scores.
5. Unlock a grimoire and document results through successful research; duplicate spells become variants or rediscovery, not new full-power spells.

User proposal: hidden originality score 30% means original contribution is 30%. Recommended refinement: apply N only to the incremental novel effect or innovation budget, not all baseline spell power (otherwise translation, established combinations, or trivial novelty could produce absurd results). If strict P=N*P_max is desired, test it as an alternate rule for created spells, not learned spells. Novelty does not itself guarantee power; mana cost, feasibility and control still bound the effect. Keep exact N private from players and agents; offer qualitative feedback and test outcomes. Neither AI evaluation nor originality scoring is objective ground truth.

## Casting (provisional)
A spell's maximum design output B is independent of caster. Let U be the fraction/coverage of required understanding (section gates override simple percentages), Q the execution/control factor, and M the resource/output limitation. A bounded baseline might use P = B * U * Q * M. Novel effects have separate novelty-budget limitation. Current mana must cover validated cost, and output rate limits delivery; cap effects per target, time, range and resource. Caster's current conditions and skills matter. Same learned spell can produce different results across characters. Fully understood magic does not imply adequate mana or perfect execution. Casting uses time and resources; high-power spells can carry proportionate costs and risk. Practice competes with martial training through shared world time.

## First vertical slice (after basic interaction)
A single Fire grimoire with a small bounded effect (e.g. warm or ignite a permitted object), sections with different difficulty, teach/read/cast actions, one mana pool and an effect log. No library or ruins map expansion yet. Then test discovery as a seeded item encounter; creation as a small restricted effect grammar, with an AI evaluator once the engine validates effects. Expand schools and effects only after tests. Test high INT/low mana vs low INT/high mana, partial interpretation, teachers, paraphrase/duplicate novelty, impossible effects, prompt injection, repeated evaluations, and martial disuse during study.

Open decisions: numerical costs/learning rates, section thresholds, novelty policy, spell effect grammar, book variants, external guide balance and rules for failed casts.
