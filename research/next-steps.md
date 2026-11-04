# Next steps (handoff, 2026-11-04)

Where the work stands, and what the next session does first. Written at the
author's request, so that a fresh session can continue without this
session's conversation. Read [../AGENTS.md](../AGENTS.md) and
[index.md](./index.md) first, then only the documents linked below that the
current step needs.

## State

- **Research decided or mostly decided:**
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
- **Conventions accepted (2026-11-04):**
  [documentation](./documentation-conventions/index.md),
  [experiment tracking](./experiment-tracking/index.md) (results in a
  private Hugging Face dataset repository),
  [coding](./coding-conventions/index.md) (package `cs238-robotaxis`,
  Python 3.12, uv, Ruff, basedpyright),
  [testing](./testing-qa/index.md), and
  [project management](./project-management-conventions/index.md) (work
  directly on `main`, no timeline beyond the course deadlines).
- **Nothing is built yet.** There is no `src/`, `tests/`, or `features/`.
- `other-project/` can be deleted by the author at any time. Everything
  this project took from it is restated under `research/`.

## First, in the fresh session

1. **Check the Hugging Face token.** The author has put it in a local `.env`
   (git-ignored) and expects a fresh session to see it. Confirm that
   `HF_TOKEN` is available without printing its value. Never commit
   `.env`, and never echo the token.
2. **Ask the author for the results repository's name.** It is still open
   in [experiment-tracking/index.md](./experiment-tracking/index.md).
3. **Rebuild the cached SF network if needed.** This session's graph and
   virtual environment lived in its scratchpad and are gone. Rebuilding
   takes about 6.5 minutes on 4 CPUs with
   [simulation/evidence/build_sf_graph.py](./simulation/evidence/build_sf_graph.py),
   following [simulation/evidence/README.md](./simulation/evidence/README.md)
   for the pinned inputs and checksum. Overpass resets connections from
   these sessions, so the BBBike extract is used.

## Then, in order (accepted by the author, 2026-11-03)

1. **Research `scenario-and-data/`:**
   - the tunnel layout and its entry and exit points;
   - the number and locations of depots;
   - fleet size;
   - fitting the per-period origin and destination mixtures (and the total
     demand rate) to real data;
   - fixed signal timing plans.
2. **Research `evaluation/`:** metrics (for example, average travel times
   on popular routes by time of day), seeds, and keeping training and
   evaluation days apart.
3. **First feature: the simulator core.** Plan it under `features/` per the
   project-management conventions. Build the network, the batched queue
   simulator with signals, and the scripted policies. Then run a full-city
   day on CPU with scripted policies, and measure its real speed and cost.
   That measurement replaces the estimates in
   [compute-infrastructure/index.md](./compute-infrastructure/index.md)
   before any training plan is committed to.

Each step is discussed with the author before execution (AGENTS.md,
"Discuss before executing"). Paid runs need the author's explicit go-ahead
with a cost estimate.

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
