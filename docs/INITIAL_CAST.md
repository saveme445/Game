# Initial cast — 12 provisional adults, two settlements

Current executable prototype has six adult-style test avatars (Alden through Felix) in one settlement. The planned first meaningful cast is twelve adults, six per country. Ages, roles, relationships, nationality, personalities and occupations below are design proposals, not current save facts. The player is born into the postwar baby boom; exact playable age/time skip is unresolved. Adults here form the initial reconstruction generation, not all player-cohort births. No mandatory hero or controller label.

| ID | Name | Nation | Approx age at year 0 | Initial occupation/status | Personal concern |
|---|---|---|---:|---|---|
| a | Alden | STATE_A | 24 | demobilized transport worker | explore, find stable work |
| b | Beren | STATE_A | 27 | apprentice mason | stones, learn construction |
| c | Celia | STATE_A | 32 | displaced former textile worker | security, rest, independence |
| d | Daren | STATE_A | 35 | carpenter | materials, income, rebuilding |
| e | Elina | STATE_A | 29 | community food distribution worker | help others, fair distribution |
| f | Felix | STATE_A | 21 | unemployed returning civilian | food, exploration, new opportunities |
| g | Mira | STATE_B | 30 | teacher | reopen school, preserve books |
| h | Rowan | STATE_B | 34 | demobilized guard | civilian life, family |
| i | Neris | STATE_B | 28 | farmer | reclaim land, food security |
| j | Soren | STATE_B | 26 | apprentice archivist | knowledge, history |
| k | Liora | STATE_B | 33 | carpenter | reconstruction, craft |
| l | Tavin | STATE_B | 23 | unemployed | autonomy, uncertain future |

Both states publicly use the same Kingdom of Asteria name, flag and emblem; STATE_A and STATE_B are private developer IDs, not character-visible national names. STATE_A = WEST (divine-right monarchy), STATE_B = EAST (theistic constitutional system, elected and divinely crowned prime minister), provisional internal mapping. See WORLD_SETTING.md v0.5. Rulers, popes and noble households must be added in a later population expansion; the twelve-adult proposal is not a complete government or society.

## Sparse objective relationships (proposed)
- Daren -> Beren: craft mentor; reciprocal apprentice role.
- Elina and Felix: adult siblings.
- Mira -> Soren: former teacher/student.
- Rowan and Neris: adult partners, mutual relationship.
No other relationship presumed. A shared country or settlement is not automatically friendship. No cross-border acquaintance assumed at start. No forced pairing, prescribed emotional values or guaranteed future behavior. Initial unknowns remain unknown; actual encounters can form new directed edges. Each character has an independent social contact ledger (first/last interaction, event references, perceived roles, opinion, familiarity, relationship status, consent/commitment events where relevant). Store objective links once, reciprocal/directional semantics explicit, emotional appraisal per observer. Record work, family and social history even if no current affinity change. Do not expose hidden facts or other characters' private opinions to agents.
