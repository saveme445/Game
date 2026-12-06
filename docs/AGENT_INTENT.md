# Intent-driven agents — planned replacement for reactive decisions

Current agent.py receives a finite numbered list and returns one action_index. The model is stochastic, not a random uniform sampler; the prior logs show interest-consistent choices but do not establish causal motives. No motives were logged, so reasons for prior gifts are unknown. Helping is not necessarily materially profitable: altruism, duties, friendship, reciprocity, guilt, reputation, values, boredom, mistakes and impulse can all matter. Do not force everyone to optimize wealth or to act benevolently.

## Intent and action separation
1. Observe only accessible facts and remembered beliefs. Include relevant personal needs, commitments, skills, resources, expectations, current relationships and uncertainty.
2. Maintain competing goals over time: survival, work, curiosity, rest, wealth, meaning, affiliation, status, autonomy, etc. Allow conflicting goals, abandonment and inactivity.
3. Ask the model for a concise declared intention, expected consequence and a structured proposed action or bounded plan. The declared rationale is a model-generated explanation, not a verified causal chain of thought. Store it separately from actual consequences.
4. Use general composable verbs and world object affordances, not exhaustive narrative choices. Free text speech and high-level novel proposal are allowed inputs; engine validates object, target, knowledge, consent where required, costs, time and capability. An unsupported proposal is recorded as an attempt or request for a new capability, never arbitrary world mutation.
5. Execute through the same authoritative interface for human and AI. Replan when obstacles, needs, requests or new information arise. Remember relevant outcomes and distinguish what was observed from inferred.
6. Permit rest, waiting, refusal, abandoning a job, changing a goal and long-term commitments. Avoid forcing constant activity or altruism. Use bounded schedules, explicit progress, reasonable memory retrieval and no infinite free action loops.

## Future proposal schema (not executable yet)
intent (short statement), goal_id (optional), expected_outcome (short), action {verb, target_id, object_id, args}, alternative (optional). Engine returns accepted/rejected, factual reason, duration and effects. Private motives and player/AI control provenance are developer diagnostics, not public world facts. Humans can use the same action/intent interface. No generated Python, shell code, arbitrary commands, or external tools from agents. New general game capabilities require developer implementation and validation; novelty comes from recombination, goals, speech, social agreements, and discovery, not unrestricted engine access.

Examples of intended emergent behavior (not actual test outcomes): a character offers a stone in exchange for a meal, asks a neighbor to cooperate on a repair, refuses a job, reserves food for a relative, opens an unplanned reading group, or chooses to remain idle. None should require a prewritten quest for that specific scenario. Dialogue, agreements, scheduling, object uses and economy must exist for these to have durable consequences.

## Evaluation
Use matched seeds, same observation with different personalities/needs/relations, multiple live-model runs, baseline uniform random selection, and explicit behavior metrics (goal adherence, action repetition, accepted novel proposals, consistency under changed needs, resource consequences, reciprocity, refusal and long-horizon outcomes). Do not score stated motivation as truth or reward novelty alone. Use mocked completions for engine/validation CI; local Ollama for behavioral tests. Current runtime stays unchanged until the next implementation slice.

## Implemented v0.1 slice
The pixel client now uses a bounded declared thought plus structured proposal rather than action_index. The original agent.decide remains available for comparison. Persistent minds, four recalled memories, speech and factual outcome feedback are implemented; goal hierarchy, full open-ended world affordances and agreements remain future work. See THOUGHT_NETWORK.md.

## Grounding correction
Observed 43-turn local trace had 15 failures: 8 object not present, 5 item unavailable, 2 not adjacent; repeated speech also occurred. The pixel client now maps model-selected dynamic affordance references to real engine actions, preserving free intent, goal and speech rather than requiring model-generated IDs. One correction attempt on malformed selection or identical recent speech; on a second failure the observer pauses, rather than secretly acting on the character's behalf. The catalog is a physical capability interface, not a fixed narrative script. Existing direct proposal path remains for comparison. No claim of improved live-model success until measured.
