# Next steps (handoff, 2026-11-04)

Where the work stands, and what the next session does first. Written at the
author's request, so that a fresh session can continue without this
session's conversation. Read [../AGENTS.md](../AGENTS.md) and
[index.md](./index.md) first, then only the documents linked below that the
current step needs.

## State

- **Research decided** (small open items remain in each document):
  - [simulation/](./simulation/index.md): road-segment queue model, own
    PyTorch simulator, full-city traffic, OSM network via BBBike, SFMTA
    signals and speed limits, one-way streets followed;
  - [agent-interface/](./agent-interface/index.md): human and robotaxi
    policies;
  - [learning-methods/](./learning-methods/index.md): rewards, scripted
    robotaxi policy, shallow UCB1 search over the static road map, and
    alternating training phases on 1–2 hour windows started from per-phase
    snapshots;
  - [compute-infrastructure/](./compute-infrastructure/index.md): 300 Colab
    Pro units, free CPU first.
  - [scenario-and-data/](./scenario-and-data/index.md) (2026-11-04):
    Geary/19th Ave tunnel with six portals and signal priority, 5,700
    robotaxis, six depots, demand fitted to SFCTA, ride-hail, CMP and NHTS
    data;
  - [evaluation/](./evaluation/index.md) (2026-11-04): door-to-door
    travel time on five routes and all trips, five setups (H, S0, S1, L0,
    L1), questions Q1–Q4, 10 paired evaluation days, separate train and
    eval seed namespaces, and a check of the surface-only setups against
    CMP speeds.
- **Conventions accepted (2026-11-04):**
  [documentation](./documentation-conventions/index.md),
  [experiment tracking](./experiment-tracking/index.md) (results in a
  private Hugging Face dataset repository),
  [coding](./coding-conventions/index.md) (package `cs238-robotaxis`,
  Python 3.12, uv, Ruff, basedpyright),
  [testing](./testing-qa/index.md), and
  [project management](./project-management-conventions/index.md) (work
  directly on `main`, no timeline beyond the course deadlines).
- **Features planned (2026-11-04)** in [../features/index.md](../features/index.md):
  six units, built in order. **The project skeleton and the road network
  build are complete** (2026-11-04); the queue simulator is next, including
  the stop-sign departure rules of
  [scenario-and-data/stop-control.md](./scenario-and-data/stop-control.md).
- `other-project/` can be deleted by the author at any time. Everything
  this project took from it is restated under `research/`.

## Done at the start of the second session (2026-11-04)

1. `HF_TOKEN` is available in the cloud session's environment (there is no
   `.env` in the checkout). Its scope is still open, see
   [experiment-tracking/index.md](./experiment-tracking/index.md).
2. The results repository is `nicolasnicbk/cs238-robotaxis-results`
   (private, created).
3. The author allowed this session to push to `main` (2026-11-04), as the
   project-management conventions require.

**The SF network** is built by
`uv run --group network-build python -m cs238_robotaxis.network.build`
(about 80 s and 1 GB the first time; see [../README.md](../README.md)). It
downloads the pinned inputs into `data/raw/` and verifies their checksums.
`data/` is git-ignored, so a fresh session rebuilds it.

## Then, in order (accepted by the author, 2026-11-03)

**Next: step 3, the simulator core**, split into the six features in
[../features/index.md](../features/index.md). Steps 1 and 2 are done.

1. **Research [`scenario-and-data/`](./scenario-and-data/index.md)**
   (**decided 2026-11-04**: tunnel layout, depots, fleet size, the demand
   fit, and signal timing with priority at tunnel portals; a few details
   remain proposals in each document):
   - the tunnel layout and its entry and exit points;
   - the number and locations of depots;
   - fleet size;
   - fitting the per-period origin and destination mixtures (and the total
     demand rate) to real data;
   - fixed signal timing plans.
2. **Research [`evaluation/`](./evaluation/index.md)** (decided
   2026-11-04): metrics (for example, average travel times
   on popular routes by time of day), seeds, and keeping training and
   evaluation days apart.
3. **First feature: the simulator core.** Plan it under `features/` per the
   project-management conventions. Build the network, the batched queue
   simulator with signals, and the scripted policies. Then run a full-city
   day on CPU with scripted policies, and measure its real speed and cost.
   That measurement replaces the estimates in
   [compute-infrastructure/index.md](./compute-infrastructure/index.md)
   before any training plan is committed to.

Every external source goes into [sources.md](./sources.md) in the same
change that cites it (author, 2026-11-04).

Each step is discussed with the author before execution (AGENTS.md,
"Discuss before executing"). Paid runs need the author's explicit go-ahead
with a cost estimate.

## Follow-up experiments noted for after the milestone

- **A full tunnel loop with side ramps** (author, 2026-11-04), if the
  corridor's end portals turn out to be chokepoints. See
  [scenario-and-data/tunnel-layout.md](./scenario-and-data/tunnel-layout.md).

## Still open from earlier discussion

The open questions are listed in each document, under "Open questions".
The ones that matter soonest:

- [learning-methods/rewards.md](./learning-methods/rewards.md): the
  fare-to-cost ratio, and the common unit for fare and cost.
- [learning-methods/index.md](./learning-methods/index.md): travel times
  inside the search, and how the value function is trained.
- [learning-methods/training-schedule.md](./learning-methods/training-schedule.md):
  replay buffer size, and whether the value is a state-action value.
- [simulation/demand-model.md](./simulation/demand-model.md): very short
  trips, interpolation between periods, and the scope of demand.
