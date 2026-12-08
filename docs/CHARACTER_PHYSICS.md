# Character physics v08 — experimental milestone
Source baseline: dev/alpha13-party-art (6e7495ef). No authoritative combat rules or public playtest modified.

## Implemented
- SI-unit fixed substep (240 Hz), reduced torso/weapon yaw model, capped PD actuators, equal/opposite arm motor torque, independent pelvis translation with bounded horizontal ground force.
- Analytic tangential impact impulse, restitution and kinetic-energy loss. Contact is a one-shot angular threshold, not general 3D collision detection. No damage conversion.
- Two test weapons with identical geometry, different mass (1.4 and 3 kg). Parameters are illustrative, not measured human strength or equipment data.
- Run: python -m unittest -v test_character_physics; python character_physics.py.
- Local reference tests passed: six tests; 600 substeps for each mass. 1.4 kg impact at 1.25 s, impulse 6.45448 Ns; 3 kg at 1.36667 s, impulse 10.58622 Ns. Reported times are substep end times.

## Contract and limitations
The simulation is NOT a full rigid-body or articulated human physics engine. Normal force is approximated as mg; friction limit is a scalar bound, ground yaw torque is an independently capped controller. The weapon and arms are lumped into one inertia, no vertical movement, muscle model, foot-contact solve, shoulder/wrist limits, self collision, or terrain interaction. Target translates freely after a single simplified impact. Rendered mannequin is an external positional IK visualization, not a Godot-integrated rig.

## Integration roadmap
Keep existing Python game authority and grid combat until opt-in validation. Introduce a fixed-step mechanics API with explicit unit conversion and deterministic state; consume movement/physical/magic intents separately. Add full-body articulated joint limits, contact/ground support and continuous geometric swept collision before using hit results. Map validated contact events to the existing combat damage model using separately calibrated rules. Add movement, guard and recovery clips; then retarget to six actors. Godot presentation should consume authoritative state, not invent a second gameplay hit outcome. Future material, projectile, environmental and fictional magic field subsystems should share units where applicable, without claiming real fluid/thermal physics from game-energy units.
