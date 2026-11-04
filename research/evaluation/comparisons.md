# Comparisons

Which configurations are evaluated, and which policies each one uses.
Status: **proposal by the agent (2026-11-04), awaiting the author.**

## Agent's proposals (awaiting the author's confirmation)

1. **Five configurations ("arms"):**

   | Arm | Robotaxis | Tunnels (and portal signal priority) |
   |---|---|---|
   | H | none: every human drives | no |
   | S0 | scripted policy | no |
   | S1 | scripted policy | yes |
   | L0 | learned policy, trained without tunnels | no |
   | L1 | learned policy, trained with tunnels | yes |

   H is the proposal's baseline ("human transit behavior assuming that
   the humans drive personal vehicles").
2. **Each question compares two arms that differ in one thing:**
   - **Q1, the project's question: do tunnels help, with learned
     robotaxis?** L1 against L0.
   - Q2: does learning help, given tunnels? L1 against S1.
   - Q3: do tunnels help scripted robotaxis? S1 against S0.
   - Q4: do robotaxis help at all, compared with everyone driving? S0
     against H.
3. **The "one thing" in Q1 is the city, and everything trained in it.**
   The tunnel world and the no-tunnel world each run the full four-phase
   schedule with the same code, budget and training seeds. Each arm is
   then evaluated with its own world's final policies (human and robotaxi
   from phases 3 and 4). So Q1 measures a city with tunnels against a city
   without, including how humans adapt to it. This follows the recorded
   interpretation that the no-tunnel comparison "runs the same schedule on
   a network without tunnels".
4. **Human policy per arm:** H, S0 and S1 use the phase-1 human policy of
   their world (trained against scripted robotaxis). L0 and L1 use their
   world's phase-3 human policy.
5. **Cost:** this needs two full training schedules (with and without
   tunnels), not one. The cost is estimated once the simulator's speed is
   measured (the first feature).

## Open questions (nobody has decided)

- The arms and questions above, in particular whether Q1 compares whole
  trained worlds (proposal 3) or holds the human policy fixed across both
  arms.
- Whether Q4 is needed for the milestone.
- What "well enough" means for stopping the alternating training
  ([../learning-methods/training-schedule.md](../learning-methods/training-schedule.md)).
