# Simulator engine

How the project's own Python simulator (decided by the author, 2026-11-03)
is built, and whether it builds on an existing one.

## Decided by the author (2026-11-03)

1. **PyTorch** for the simulator's batched computation, the networks, and
   the tree search. The author is more familiar with it. This means the
   batched UCB1 search is written for the project, rather than taken from
   mctx (JAX).
2. **All traffic is simulated, across the whole city.** No population
   sampling, because all traffic together determines congestion.
3. **Shallow search.** At a junction with only one sensible exit, that exit
   is taken without searching.
4. **One-way directions are followed** (see
   [road-network.md](./road-network.md)).

Everything below is evidence and proposals by the agent (2026-11-03),
awaiting review.

## Candidate base: UXsim

[UXsim](https://github.com/toruseo/UXsim) 1.15.1 is a Python traffic
simulator under the MIT licence, with an optional C++ engine
([technical overview, arXiv 2309.17114](https://arxiv.org/pdf/2309.17114)).
It models traffic per road segment, using kinematic wave theory, so it is
close to the decided model. It already has:

- signals per node, with green times per phase and signal groups per link;
- a taxi mode and a `TaxiHandler` for trip requests;
- step-wise execution (`exec_simulation(until_t=...)`);
- a per-vehicle hook for choosing the next link (`route_next_link_choice`).

**Measured on the SF graph** (10,048 junctions, 27,749 segments; 15 simulated
minutes at 83,000 vehicles per hour, the daily average of the central
estimate; uniform random origins and destinations; C++ engine; 4 CPUs):

| Setting | Wall-clock | Speed vs real time | Peak memory |
|---|---|---|---|
| Platoons of 5 vehicles, default route updates every 600 s | 117 s | 7.7× | 11.2 GB |
| Platoons of 5, route updates disabled after the first | 75 s | 12× | 10.5 GB |

These are single runs, not repeated. At 7.7–12× real time, one simulated
day takes about 2–3 hours, before any learned policy runs.

**Why it does not fit as the base (agent's assessment):**

- **Vehicles move in platoons.** By default, 5 vehicles move together as one
  unit (`deltan=5`). Individually controlled robotaxis need `deltan=1`, which
  means 5× as many units and a 1 s step instead of 5 s, so it is slower than
  the table.
- **Its routing model is not ours.** It computes all-pairs shortest paths
  for its own route choice. That is the 10 GB of memory, and the project's
  policies replace that routing anyway.
- **Policies would act through Python callbacks one vehicle at a time.** At
  the scale below, that alone is too slow.

UXsim remains useful as a **reference** for checking our simulator: run
both on a small network with the same demand, and compare link flows and
travel times. That is a check with a known answer (AGENTS.md, "Verify
against intent").

## Own simulator: the load it must carry

**Junction decisions.** The mean segment is 114 m long (3,157 km over 27,749
segments), about 10 s at 25 mph and longer in congestion. A driving vehicle
therefore reaches a junction every 10–20 s. With about 670,000
vehicle-hours per day (central case,
[vehicle-load-estimate.md](./vehicle-load-estimate.md)), that is about
**1–2.5 × 10⁸ turn decisions per simulated day** at full scale.

**Tree search.** With 32 search simulations per decision (the mctx default
in its examples; *assumption*), that is 4–8 × 10⁹ value-network
evaluations per simulated day. A small MLP (64 inputs, two hidden layers of
128 units) runs at about 1.3 M evaluations per second, batched, on this
session's 4 CPUs with numpy. That gives about **1–2 CPU-hours per simulated
day for network evaluations alone** at full scale. A GPU would be faster,
but by how much was not measured.

**Implication.** Every per-vehicle operation has to be batched across
vehicles. Nothing can run per vehicle in Python. Even batched, full-scale
days are expensive enough that the scale of training needs deciding (see
[../compute-infrastructure/index.md](../compute-infrastructure/index.md)).

## Proposed design (agent's proposal, awaiting review)

- **Arrays, not objects.** Segment queues, vehicle states, and signals live
  in arrays. One step updates all of them at once.
- **Batched decisions.** At each step, every vehicle reaching a junction is
  gathered into one batch, and the policy (with its search) runs once for
  the whole batch.
- ~~**Batched search with mctx**~~ (not used: PyTorch was chosen).
  [DeepMind mctx](https://github.com/google-deepmind/mctx) is a JAX library
  that runs MCTS over batches with JIT compilation. Its built-in policies
  use a policy prior (MuZero-style selection) or Gumbel sampling, not plain
  UCB1. Its generic `search` function takes `root_action_selection_fn` and
  `interior_action_selection_fn` as arguments, so UCB1 as decided can be
  supplied. This was checked in the source of mctx 0.0.71 from PyPI
  (`mctx/_src/search.py`).
- mctx's design (batched trees as arrays, selection and expansion run for
  the whole batch at once) is still a useful reference for writing the
  PyTorch search.
- **"Sensible exit"** means any outgoing segment except an immediate U-turn
  back to where the vehicle came from. Measured on the SF graph, per
  junction arrival:

  | Sensible exits | 0 (dead end) | 1 | 2 | 3 | 4+ |
  |---|---|---|---|---|---|
  | Share of arrivals | 3.3% | 9.9% | 45.1% | 40.9% | 0.8% |

  At a dead end the only move is the U-turn, which must be allowed.
  Skipping the search at single-exit junctions saves about 10% of
  searches. A shallow search is the main saving.

## Open questions (nobody has decided)

- **Search depth and simulations per decision.** The starting values are 8
  simulations and 2–3 junctions of lookahead (accepted 2026-11-03), to be
  adjusted once measured.
- Simulation step length: 1 s is typical for queue models. The proposal's
  0.25 s is far finer than a queue model needs.
- The scale of training: see
  [../compute-infrastructure/index.md](../compute-infrastructure/index.md).
