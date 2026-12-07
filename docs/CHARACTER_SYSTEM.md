# Character system v0.1 — design baseline

All characters use identical data and rules regardless of controller. Fields below are designed for extension; not all need active mechanics in the first prototype.

## Base attributes
Scale 0–100, with 50 approximately ordinary adult capability; not a real psychological measure. No fixed point budget or job lock. A value describes potential capability, not knowledge, morality or current performance. Use the following 38 existing attributes plus five magic-specific attributes.

| Group | Attributes (code — definition) |
|---|---|
| Physical (8) | STR strength; END endurance; CON constitution; AGI agility; DEX dexterity; BAL balance; REF reflex; SPD speed |
| Sensory (7) | VIS vision; HEA hearing; SML smell; TCH touch; TAS taste; PER perception; SPA spatial awareness |
| Cognitive (9) | INT reasoning/intelligence; MEM memory; LRN learning; CRE creativity; FOC concentration; JDG judgment; ADP adaptability; PLN planning; ITU intuition |
| Mental (6) | WIL willpower; RES resilience; SCT self-control; PAT patience; EMR emotional regulation; CRG courage |
| Social (8) | CHA charisma; EMP empathy; COM communication; PSN persuasion; NEG negotiation; DCP deception; LED leadership; SOC social awareness |
| Magical (5, proposed) | MANA_CAP mana capacity potential; MANA_REC mana regeneration potential; MANA_OUT mana output rate; MANA_CTL mana control; MANA_SEN mana sensitivity |

Cold weapon proficiency is learned (sword, spear, axe, bow, shield, unarmed etc.), not an innate class trait. INT is a game abstraction for intellectual reasoning (not real IQ); MEM, LRN, CRE and FOC help magical study. Magical theory and each spell's execution proficiency are skills, not innate attributes. Mana pool/current mana and fatigue are derived/current states, not base attributes. Spell school affinities are optional later, not hard class locks.

## Hidden luck (user requirement, revised)
At character creation draw persistent base LUCK uniformly from integers 0..100 (distribution provisional), independently of controller. Hide it from the character's human or AI client and public logs. Unlike ordinary conditioning it does not drift through routine actions, but trusted world events may permanently change it: L_next = clamp(L + event_delta, 0, 100). Temporary blessings, curses, faith contracts and objects may separately modify effective luck or outcome distributions without changing the base. Phase 2 implements the persistent value and trusted event hook, not an event catalog or temporary modifier system. Save privately and use seeded RNG in tests. Luck affects future opportunities and spell outcome distributions, not a universal success bonus. Low luck can yield rare miracles rather than strictly inferior outcomes; see [Magic system](MAGIC_SYSTEM.md).

## Conditioning vs skill
Keep base aptitude/long-term developed capacity A, conditioning C in [0,1], and current state separate. Proposed effective attribute A_eff = A*(0.5+0.5*C) before acute fatigue etc. The floor and rates are tuning parameters, not finalized. Conditioning increases with relevant practice plus recovery and decays after disuse; per-attribute time constants differ. For example strength/endurance decay after inactivity; magical control also requires practice; sensory attributes and long-term knowledge should not automatically decay like muscles. Maintain bounded values, avoid double-penalizing the same inactivity in both A and C. Skills separately track knowledge/proficiency and optional rust. Long-term growth changes A slowly. Time allocation creates opportunity cost: a warrior studying magic may lose combat conditioning and practice, without a class restriction or automatic penalty just for learning magic.

## Body and mind
Current HP, stamina, hunger, mana, happiness, stress, boredom, satisfaction and motivation; later thirst, sleepiness, loneliness, fear, pain, anger. Attribute effectiveness depends on conditions. Stamina capacity and regeneration depend mainly on END/CON. For comparable relative-effort training, stronger characters can produce more absolute work and consume more energy. Proposed action energy cost = base + load/work term + relative intensity term. At equal END, STR 90 exercising at the same relative intensity as STR 50 may fatigue sooner if output is greater; for identical absolute light work, higher STR need not be penalized. Avoid blanket STR drain on all actions. Mana use can also impose mental/physical fatigue.

## Skills and personality
Open hierarchical skills, separate from attributes: combat, survival, production, academic, social, arts, magic. Knowledge, practice, skill rust and conditioning are distinct. First active skills: observation, exploration, gathering, unarmed combat (if enabled), trade, cooking later.
16 personality dimensions (0–100): openness, conscientiousness, extraversion, agreeableness, neuroticism, curiosity, ambition, risk-taking, altruism, honesty, loyalty, greed, aggression, independence, competitiveness, sociability. These are tendencies, not scripted decisions.

## Interests (user requirement)
Free-form interests including nonproductive hobbies, occupations or unusual topics. Each character's active interests share exactly 100%; weights reflect recent voluntary engagement and preference, not skill or occupation. Proposed update: add evidence to an interest based on time/engagement, then normalize all weights; remove entries strictly below 5% and renormalize remaining. Use a slower update for compulsory work than voluntary activity, since doing disliked work is not necessarily liking it. Keep historical interests separately, allow new interests to emerge via a candidate accumulator or explicit discovery; otherwise a new interest under 5% could never survive. If all removed or no interest is known, record unallocated/undiscovered interest or initialize one; behavior and thresholds are provisional. Avoid repeated aliases (walking/strolling). Interest share may unlock later quests or special skills, never directly grants mastery. Record event time and satisfaction independently.

## Occupation and performance
Open job hierarchy (Adventurer/Scout, Swordsman, Warrior, Rogue; Worker; Artisan; Merchant; Professional; Government; unemployed etc.). Jobs can coexist or change. A job is factual work/contract, not a class lock; current world must support the job. Distinguish job interest, ability, skill, effort, rewards, duty, environment, fatigue, job satisfaction and necessity. High skill/low interest may yield excellent results; high interest/low skill may yield poor results; burnout, financial necessity, training and job fit matter. Performance depends on relevant effective attributes, skills, actual effort and conditions; effort is influenced by goals, duty, rewards and interest. No fixed formula yet.

## Identity and reputation
Separate objective facts, occupation, self-identity, private perceptions and public reputation. Each observer maintains beliefs about others with evidence/source/confidence/time; rumors do not rewrite facts. Reputation summarizes beliefs scoped to a community, including fame, trust, respect, fear, perceived competence/morality/influence and free-form labels. Unknown is not a negative rating. Multiple labels and conflicting beliefs are allowed. Legal status is authoritative and separate from rumors; actual warrants require a legal authority when implemented. False allegations may result in negative reputation. Private memories and hidden stats must not be public.

## Goals and memory
Short/long term goals, values, personal memories, relationship-specific trust/affection, observed information vs hearsay. Agents can revise goals based on experience. Only engine-verified action effects update objective world state.

## Acceptance
Create/save/load human- or AI-controlled characters with identical schema, validate ranges, persist hidden luck, assert interest invariant and pruning, compare conditioning after activity/inactivity, and distinguish public vs private observations. Initial mechanics can be small even with complete schema. All numerical formulas above are proposals pending tests.

## Faith and adversity history (design extension)
Fictional devotion and adversity-tested faith are separate from personality, interests, and current resolve. Preserve verified world-event history and meaningful commitment decisions; sustained faith through serious adversity, not repeated prayers or manufactured setbacks, qualifies for miracle probability bonuses. Store belief-specific obligations and changes privately. See [magic system](MAGIC_SYSTEM.md). These fields and event mechanics are not yet implemented.

## Life profile and belief routes (v0.5 extension)
Beliefs can concern gods, self, work, family or ideals. Non-divine beliefs influence resolve rather than divine miracle probability; pragmatism and demon contracts are distinct. See [Life Profile](LIFE_PROFILE.md) for event history, behavior profiling and contract mechanics. These remain design only.

## Directed bonds
See [Bond system](BOND_SYSTEM.md). Separate objective family/partner/work/teacher relationships from asymmetric subjective affinity, attraction, trust, obligation and other traits. Gift impressions are the first implemented slice in MapWorld; relationship role transitions are design only.


## v0.2 attribute-to-skill bridge
Actual runtime: 43 base attributes and 16 personality scores, 0..100 (most initial values 50); separate conditioning, skill dict, interests, beliefs and goals. Effective attribute A*(0.5+0.5*C) is implemented. END determines max stamina; base MANA_CAP determines current mana cap; STR/conditioning participates in abstract food contests. Behavior feedback can slowly alter ambition, conscientiousness, honesty and judgment conditioning under specific evidence conditions. General skill experience, instruction, disuse, mastery, full magic learning/casting and mana regeneration are not active.

New pure prototype skill_model.py separates aptitude (weighted effective attributes), practice gain (bounded diminishing return using time, learning, concentration, memory, adaptation, quality and effort) and work performance (.4 aptitude + .6 proficiency, scaled by effort and acute state). It does not mutate Character or grant skill automatically. Example farming weights END/DEX/PER/JDG; other skills choose own weights. Interest influences selected effort, not automatic proficiency. Job/education access is independent of intrinsic ability. Magic readiness prototype checks required concept thresholds, current mana, effective mana output and living state; intensity and precision use distinct combinations of coverage, proficiency, output and control. It does not pay mana, sample hidden luck, or execute effects. These experimental coefficients are provisional. See MAGIC_SYSTEM.md for the established luck/faith/seal formulas and concept graph; no replacement of those mechanics.


## Future breakthrough system
Keep diminishing-return practice growth, but distinguish ordinary proficiency ceiling from a new mastery tier. Reaching high proficiency can open individualized challenges, original research, teacher-guided trials or demanding real accomplishments; the player/AI may decline. A verified achievement can unlock a new tier, new capability, or slowly extend an attribute potential cap where appropriate. No automatic breakthrough from time spent or repeated trivial actions; avoid resetting learned knowledge, forced linear quests, and unlimited stat inflation. Ordinary 0..100 schema remains unchanged until migration and balance are implemented.

## Slow mastery and rare breakthrough prototype
Ordinary proficiency is difficult: practice exponent rate reduced from .02 to .002 per hour before aptitude/effort/quality factors. Provisional ordinary gate P>=90 and 1500 verified hours; advanced P>=98, 3000 verified hours, three distinct accomplishments and expert trial. A separate verified advanced challenge may grant a new realm. A genuinely rare, unique opportunity can bypass progression even for very low luck; provisional probability .001+.009*(L/100)^3 per qualified event, never per ordinary action. An event ledger and deduplication are required before live use. A realm unlock does not fabricate concept knowledge, bypass mana costs, or grant an arbitrary spell. These are pure evaluators, not live progression or a replacement for established magic miracle rules.

## Current rule precedence
See [LUCK_AND_MASTERY.md](LUCK_AND_MASTERY.md) for the corrected low-luck miracle distribution and ordinary learning multipliers. Earlier increasing-luck rare realm formula is superseded.
