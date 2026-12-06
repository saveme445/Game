# Visual design notes / 遊戲設計圖解

This document reconstructs the earlier conversation's system diagrams and illustrative examples in GitHub-compatible Mermaid and SVG. It is a design archive, not a claim that every system is implemented. External concept-art thumbnails and original chat-only interactive widgets are not embedded; their functional content is represented by diagrams, tables and examples. All coefficients and examples are illustrative unless specified as requirements.

## Project vision and roadmap

```mermaid
flowchart LR
 A[Text RPG] --> B[ASCII RPG]
 B --> C[Pixel art RPG]
 C --> D[Turn-based tactical RPG]
 D --> E[3D world - long term]
 F[Shared world rules and action interface] --- A
 F --- B
 F --- C
 F --- D
 F --- E
```

A minimal world with rich characters, shared human/AI actions, no mandatory story. Future professions, economies, societies and quests emerge from actions and world rules, not scripted story outcomes. No coordinate map in v0.1. Later renderers map locations to tiles; real-time 3D requires additional spatial and motor control.

## Directory-style world and movement

```mermaid
flowchart TD
 W[World/] --> H[Home]
 W --> X[Wilderness]
 H <-->|30 minutes in current prototype| X
```

| Home | Wilderness |
|---|---|
| Shared residence, rest, stored objects, interaction | Finite food/wood/stone, exploration, interaction |
| Safer; better rest recovery | Lower rest recovery; later danger |
| No native resource gathering | Resource gathering |
The directory hierarchy and travel graph are separate concepts for later expansion.

## Character structure

```mermaid
flowchart TD
 C[Character] --- A[43 attributes + hidden luck]
 C --- S[Skills and conditioning]
 C --- P[16 personality traits]
 C --- I[Open interests totaling 100 percent]
 C --- O[Occupations]
 C --- M[Memory and goals]
 C --- R[Relationships and private beliefs]
 C --- Q[Self identity and public reputation]
 C --- B[Physical and mental condition]
```

Attributes by category: physical 8, sensory 7, cognitive 9, mental 6, social 8, magical 5. Separate factual occupation, actual abilities, self-identity and social perception. A chef can be a skilled swordsman, love collecting stones and be falsely considered a criminal. Refer to [character definitions](CHARACTER_SYSTEM.md) for all attribute names and rules.

### Work and interest
| Interest | Skill | Example |
|---|---|---|
| High | High | Enjoys work, expert, may burn out |
| High | Low | Enthusiastic beginner |
| Low | High | Responsible professional, works for family/income |
| Low | Low | May perform poorly or stay for necessity |
Illustrative work performance: effort = .3 interest + .4 duty + .3 reward; output = (.35 ability + .45 skill + .2 effort)(.4 + .6 condition/100). Not a final formula. For interest=20, ability=85, skill=90, duty=90, reward=70, condition=85, effort=63 and output=75.39 (rounded).

Interest example: stones 35%, magic research 25%, walking 20%, swordsmanship 15%, cooking 5%. Add engagement weight 10 to stones, normalize, prune entries below 5%, normalize again. The resulting four active shares are 42.86%, 23.81%, 19.05%, 14.29%. New interests require a candidate stage; compulsory work should not automatically increase enjoyment.

## Conditioning and stamina
```mermaid
flowchart LR
 A[Base ability] --> E[Effective ability]
 C[Conditioning / disuse] --> E
 D[Current fatigue and health] --> E
 S[Learned skill] --> O[Action performance]
 E --> O
```
Example: base STR=90, C(t)=exp(-0.015 t) for complete disuse; A_eff=90(0.5+0.5 C). At 90 days ~56.7, at 180 days ~48.0. Occasional practice may reduce the decay rate; regular maintenance can prevent it. These are illustrative, not calibrated. Learning magic is not itself a penalty; the time unavailable for physical practice creates the tradeoff. Stamina capacity depends on endurance/constitution in the future; stronger characters may use more energy when performing greater absolute work, not necessarily for the same light load.

## Information and social identity
```mermaid
flowchart TD
 A[Objective fact: A did not steal] --> B[Belief system does not rewrite fact]
 C[False rumor from B] --> D[Observer C believes]
 C --> E[Observer D doubts]
 C --> F[Observer E rejects]
 D --> G[Community reputation]
 E --> G
 F --> G
 G --> H[Social label may be thief]
 B --> I[Legal status remains separate]
```
One person may be known as a friend, a thief, a stranger or an excellent gatherer by different observers. Each belief has evidence, source, confidence and time. Unknown is not negative. Public reputation is derived; legal status requires a legal authority. Future dynamic quests can emerge from rumors, resource scarcity and voluntary offers.

## Human and AI share gameplay
```mermaid
flowchart TD
 H[Human client] --> U[Same observation and action interface]
 A[Autonomous AI agent] --> U
 U --> V[Validate action and costs]
 V --> W[Authoritative world state]
 W --> O[Filtered observations]
 O --> H
 O --> A
```
Neither sees controller labels or hidden luck. AI sees only what its character can observe and submits normal gameplay actions. Local test console allows manual selection of both characters; a real authenticated multiplayer server is needed for secrecy and ownership.

## Magic system

```mermaid
flowchart TD
 M[Magic knowledge] --> W[Wind]
 M --> E[Earth]
 M --> A[Water]
 M --> F[Fire]
 M --> L[Light]
 M --> D[Dark]
 M --> U[Unknown / Rule magic]
 X[Cross-school effect] --- W
 X --- F
```
Classification is for learning. Noncombat effects (blue glowing stone, light, art, utility) may solve future problems. Discovery, learning, creation and modification are separate. See [Magic system](MAGIC_SYSTEM.md) for the detailed pipeline, price and tier rules.

### Nonlinear grimoire example
| Concept | Difficulty | Understanding |
|---|---:|---:|
| Mana guidance | 10 | 100% |
| Heat conversion | 25 | 40% |
| Fire generation | 35 | 100% |
| Shape control | 50 | 0% |
| Direction and speed | 65 | 30% |
| Complete incantation structure | 80 | 100% |

These sections need not be learned in sequence. Later understanding without necessary earlier concepts can lead to diffuse fire, unstable targeting or failure; the effect emerges from coupled knowledge, not independent chapter rewards. A teacher can explain any known section; external clues are validated notes, not automatic mastery.

### Outcome distribution
![Low/high luck distributions, including rare miracles](assets/luck-distributions.svg)

Very low luck excludes all normal casts: failure R<0.5, lesser miracle R>2 through 50, extreme miracle R>50. The conditional shifted Gamma mode ranges from approximately 50 to 5000. The original probability-mass figure shows the baseline, full devotion AND adversity, and full qualifying item cases; the revised faith-only intermediate case is in the heatmap below. The tail may extend above 5000, subject to actual feasibility and costs. See MAGIC_SYSTEM.md for current probabilities.

```mermaid
flowchart LR
 K[Understanding] --> P[Nominal effect]
 A[Ability, mana and control] --> P
 S[Spell proficiency] --> P
 C[Actually paid price] --> P
 L[Hidden luck and modifiers] --> R[Sample outcome multiplier]
 P --> V[Resolve effect]
 R --> V
 V --> G[Hard scope, resource and tier constraints]
```

### Creation vs modification
Original creation: propose an incantation, effect and price; semantic novelty determines the original effect budget. A glowing blue stone is a valid original magic even if it does no damage. Modification: learn parent spell(s) first; refine cost, control, effect or combine several spells/circles. Use inherited effect plus novel incremental contribution where appropriate. A spell may be legendary for utility rather than damage. All costs must be enforceable, and scalable partial effects require explicit semantics. Super-tier world-scale fictional magic requires proportionate world-scale constraints, not merely a declaration.

### Initial prototype and test strategy
```mermaid
flowchart LR
 A[Character schema] --> B[Two locations]
 B --> C[Validated actions and text client]
 C --> D[Agent adapter]
 D --> E[Interaction and memory]
 E --> F[Grimoire and mana]
 F --> G[Creation/modification and miracle tests]
```

Use matched profiles and repeated seeded experiments: interest in stones; work interest vs skill/duty; stamina at fixed absolute vs relative effort; conditioning loss while studying; out-of-order knowledge; rare miracle probabilities; cost validation; rumor vs fact; blinded human vs AI interaction. These are planned experiments, not measured behavior. Current code only implements the small schema/action slice.

## Life profile and magic routes (v0.5)
See [Life Profile](LIFE_PROFILE.md) for the behavior history diagram. Divine faith contributes H_f=0.60*f additively; tested faith multiplies it by M_a=1+(2/3)*a^3. q_f=.001+.349*H_f*M_a. The factorization preserves the previous probability surface. Only deity-specific faith enters this bonus; self/work beliefs influence resolve. Full faith alone yields 60% of the divine increment (21.04% absolute conditional probability), while full tested faith is needed for 35%. The image below shows the no-item, very-low-luck conditional area (not the actual spell effect).

![Divine faith and adversity](assets/faith-adversity.svg)

Divinity and curse seals counter each other's tagged effects at 3x once per direct interaction. Seals amplify paid eligible costs nonlinearly: A(r)=r^(ln(10)/ln(3)); paying 3x yields 10x. A provisional durable maximum-HP cost is 5% per unit above the original price ratio, giving 10% loss at 3x, with separate recovery mechanics planned. The seal route is distinct from miraculous luck. See MAGIC_SYSTEM.md for constraints.

### Effect-level counter example
A divine barrier with 900 durability is eroded by a curse-seal effect with base rate 10/s. The opposing multiplier yields 30/s, reducing the time to break from 90 s to 30 s. Ordinary HP damage to the owner is not tripled merely because they use divinity. Divine purification of seal effects works in reverse. Example assumes constant erosion and no repairs.
