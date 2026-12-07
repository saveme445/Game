# Life Profile — 人生經歷與行為側寫 (design)

Inspired by the reported Criminal Profile concept in GTA VI, which tracks longer-term behavior rather than only immediate wanted status. Reference: https://www.pcgamer.com/games/grand-theft-auto/gta-6-criminal-profile-honor-system-explained/ . This project's general life profile is an original extension, not a claim about GTA VI's internal algorithm.

## Separate state layers
- Objective event ledger: ID, world time, actor, action, consequence, context, witnesses, adversity severity, and relevant commitment.
- Personal memory: what the character observed or heard, including uncertainty.
- Beliefs/commitments: open-ended objects (deity, self, work, family, principles, knowledge etc.), strength, history, voluntary actions, changes.
- Life profile: derived longitudinal behavioral tendencies (persistence, pragmatism, calculating strategy, altruism, reliability, devotion, opportunism etc.). Not a single good/evil score or fixed class.
- Social perception/reputation: other characters' beliefs, not access to the objective ledger.
- Contracts: explicit in-world agreements, conditions, costs, obligations and learned powers. Not inferred simply from personality.

```mermaid
flowchart TD
 E[Verified events and choices] --> P[Longitudinal life profile]
 E --> B[Personal commitment history]
 B --> R[Resolve and ordinary skill development]
 B --> D{Deity-specific devotion?}
 D -->|Yes, tested through adversity| M[Divine skill and miracle opportunities]
 P --> C{Explicit demon contract?}
 C -->|Yes| S[Curse seal skill opportunities]
 P --> W[World opportunities and reactions]
 M --> X[Symmetric opposing effects 3x]
 S --> X
```

A character believing in themself or their profession gains resolve, not supernatural divine miracle area. Multiple commitments can coexist, conflict, weaken or recover. A character without stable commitments might become practical and calculating, but may also be kind, honest or collaborative. No forced evil route. A calculating character may choose a demon contract to gain curse seals. Divine and curse-seal eligibility and exclusivity are contract-specific; no arbitrary universal alignment lock. No AI/player difference.

## Adversity and progression
Count credible independent events, commitment before/after and actual choices over time. Never treat user declarations, idle spam, or engineered trivial failures as proof. The game must support recovery and alternatives to suffering. Only fictional in-game history is tracked. Public social reputation and private life profile remain separate. Profile changes may unlock quest opportunities, not grant arbitrary world facts.

## First prototype
Design only. Existing GUI and calculator do not implement the event ledger, belief choices, divine skills or actual demon contracts. See MAGIC_SYSTEM.md for the faith-linear/adversity-cubic probability and seal amplification. Implementation after the basic interaction and agent loop.

## Persistent bonds extension
See [Bond system](BOND_SYSTEM.md). The MapWorld prototype records successful gift events and recipient-specific affinity reactions in save v2. Other objective life relationships, emotional dimensions, mutual partnership decisions and event interpretation remain planned.


## Reconstruction setting and behavior
The setting now starts in postwar reconstruction of Clausus. Keep restricted author lore out of character memories. Record individual social contacts, obligations, employment and family links separately from private appraisal, motivation and current state. An AI-declared intention is not proof of its causal motive. See WORLD_SETTING.md, BOND_SYSTEM.md, INITIAL_CAST.md and AGENT_INTENT.md. No supernatural revelation at start.
