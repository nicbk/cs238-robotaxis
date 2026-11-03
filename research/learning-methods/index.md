# Learning methods

How the human and robotaxi policies are trained: their rewards, the
scripted robotaxi policy used to start, tree search, and the order of
training phases. Status: **stated by the author (2026-11-03), under
review.** Nothing here is built yet.

- [rewards.md](./rewards.md): what each policy is rewarded for.
- [scripted-robotaxi-policy.md](./scripted-robotaxi-policy.md): the
  deterministic robotaxi policy used in the first phase.
- [training-schedule.md](./training-schedule.md): the alternating
  training phases.

## Monte Carlo tree search (stated by the author, 2026-11-03)

Both learned policies are sampled using MCTS. At a given state, the search
lets the agent judge whether the immediate turn is likely to lead to a good
path to the destination.

## Open questions (nobody has decided)

- **The search model.** See
  [../agent-interface/index.md](../agent-interface/index.md): what MCTS
  simulates forward determines whether agents know the road map.
- **Search cost at scale.** Roughly 2M trips per day, each passing on the
  order of tens of junctions (*assumption*), gives tens of millions of turn
  decisions per simulated day. With tens of search simulations per
  decision, that is billions of network evaluations per simulated day. This
  needs a cost estimate before it is planned around: batched search on a
  GPU and the per-decision search budget are the main levers.
- **The learning algorithm** that the search is combined with (for
  example, search guided by a learned policy and value network, as in
  AlphaZero-style methods) is not yet chosen.
