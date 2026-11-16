# Comparisons

Which configurations are evaluated, and which policies each one uses.
Status: **decided by the author (2026-11-04).**

## Decided by the author (2026-11-04)

1. **The five setups H, S0, S1, L0, L1** ("I agree with the five
   setups"). Not built yet.
2. **Q1–Q3 as proposed** ("Q1-Q3 make sense"). Not built yet.
3. **Q4 is redefined** ("If asking whether robotaxis help at all, then we
   are interested in whether any of the other four setups have an advantage
   over H (humans only)"), and is included in the milestone ("We can
   include it"). Q4 compares each of S0, S1, L0 and L1 against H. Not
   built yet.
4. **Each city has its own trained human policy** (proposal 3). The
   author: "the process for training the L experiments are that we train
   the human policy a second time after first training the robotaxi
   policy, and so the human policies may differ." Not built yet.

5. **Two simpler learned setups first: L0-b and L1-b** (author,
   2026-11-16: "Let's say we start with simpler experiments: L0-b and L1-b
   where the human policy is fixed with the same deterministic strategy and
   we only train the robotaxi policy"). Humans use the scripted human
   policy, as in H, S0 and S1; only the robotaxi policy is learned, without
   tunnels (L0-b) and with them (L1-b). So L0-b against S0 and L1-b
   against S1 differ only in the robotaxi policy, and L1-b against L0-b
   only in the tunnels (and what the robotaxis learned with them). How
   they are trained: [../learning-methods/l-b-experiments.md](../learning-methods/l-b-experiments.md).
   L0 and L1, with retrained humans, stay planned for later. Not built yet.

Note on decision 3 (agent): only S0 against H changes a single thing.
S1, L0 and L1 against H each bundle several changes (robotaxis, tunnels,
learning), so they answer "is this setup better than everyone driving",
not which change caused it. Q1–Q3 isolate the causes.

## Agent's proposals (accepted 2026-11-04, Q4 changed by decision 3)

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
   - ~~Q4: do robotaxis help at all, compared with everyone driving? S0
     against H.~~ Replaced by decision 3: each of S0, S1, L0 and L1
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

- What "well enough" means for stopping the alternating training
  ([../learning-methods/training-schedule.md](../learning-methods/training-schedule.md)).
