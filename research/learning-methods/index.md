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

1. Both learned policies are sampled using MCTS. At a given state, the
   search lets the agent judge whether the immediate turn is likely to lead
   to a good path to the destination.
2. **Search over a learned value function** (2026-11-03). The policy learns
   a value function. MCTS uses it to estimate the state-action value of
   each action from samples along the tree, explores with UCB1, and chooses
   the action at the current state that maximises utility.

### Agent's interpretation (proposal, awaiting the author's confirmation)

- **The tree is expanded over the known road graph.** Expanding a child
  node needs to know where an action leads: which junction a turn reaches,
  and roughly how long it takes. The value function scores the nodes, but
  it does not supply those transitions. The proposal is: transitions come
  from the static road map; travel times come from observed congestion
  where it is visible and free-flow speeds elsewhere; and leaf nodes are
  scored by the learned value function. This means agents know the road
  map.

## Open questions (nobody has decided)

- **The search model.** The interpretation above needs confirmation.
- **Search cost at scale.** Roughly 2M trips per day, each passing on the
  order of tens of junctions (*assumption*), gives tens of millions of turn
  decisions per simulated day. With tens of search simulations per
  decision, that is billions of network evaluations per simulated day. This
  needs a cost estimate before it is planned around: batched search on a
  GPU and the per-decision search budget are the main levers.
- **How the value function is trained** (for example, on the returns of
  searched episodes as in AlphaZero-style methods, or by temporal-difference
  learning) is not yet chosen. Neither is whether a learned policy prior
  also guides the search.
