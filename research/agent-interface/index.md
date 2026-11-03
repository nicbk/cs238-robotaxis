# Agent interface

Decides what each policy observes and what it can do. The world these
policies act in is in
[../simulation/model-design.md](../simulation/model-design.md). How they
are trained is in [../learning-methods/index.md](../learning-methods/index.md).

Status: **stated by the author (2026-11-03), under review.**

- [human-policy.md](./human-policy.md): the learned human policy:
  accepting, cancelling, and turns at junctions when driving.
- [robotaxi-policy.md](./robotaxi-policy.md): the learned robotaxi policy:
  accepting passengers, resolving conflicts between robotaxis, routing,
  and depots.

The scripted robotaxi policy used in the first training phase is in
[../learning-methods/scripted-robotaxi-policy.md](../learning-methods/scripted-robotaxi-policy.md).

## Shared across both policies (stated by the author, 2026-11-03)

- **Nearby traffic.** Average vehicle speed at points on a circle of fixed
  radius around the vehicle. Once a junction is inside that radius: the
  vehicle speeds on each road into that junction, which shows which option
  is least congested.
- **Available turns** at a junction.
- **Route memory.** The route explored so far, stored in the policy's state
  as the explored subgraph of the road network (stated before 2026-11-03's
  detailed design; still assumed to apply).
- **MCTS.** Both policies are sampled using Monte Carlo tree search, so
  that the agent can judge from its state whether the immediate turn is
  likely to lead to a good path to its destination. See
  [../learning-methods/index.md](../learning-methods/index.md).

## Open questions (nobody has decided)

- **What model does MCTS search over?** A tree search needs a model of
  where each action leads. For a turn, that means knowing which roads
  follow which junctions, i.e. the road map, at least as far ahead as the
  search looks. So MCTS implies that agents know the map, which also
  settles the earlier question about map knowledge. Is the search over
  (a) the static road graph with estimated travel times, (b) a learned
  model, or (c) the full simulator state? Option (c) means copying the
  whole city for every decision, which is far too expensive at this scale.
- **How route memory is represented.** A growing subgraph does not fit a
  fixed-size observation. Options include a fixed-size set of recently
  visited junctions, a recurrent state, or a graph encoder. Decided
  together with `learning-methods/`.
- **Sensing radius, number of sample points, and decision frequency** are
  not yet chosen.
