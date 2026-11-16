# Learning methods

How the human and robotaxi policies are trained: their rewards, the
scripted robotaxi policy used to start, tree search, and the order of
training phases. Status: **stated by the author (2026-11-03), under
review.** Nothing here is built yet.

- [rewards.md](./rewards.md): what each policy is rewarded for.
- [scripted-robotaxi-policy.md](./scripted-robotaxi-policy.md): the
  deterministic robotaxi policy used in the first phase.
- [scripted-human-policy.md](./scripted-human-policy.md): the fixed
  human policy used before training (accepted 2026-11-04).
- [scripted-routing-and-trips.md](./scripted-routing-and-trips.md): how
  the scripted policies route, assign and move trips at city scale
  (decided 2026-11-05).
- [training-schedule.md](./training-schedule.md): the alternating
  training phases.
- [l-b-experiments.md](./l-b-experiments.md): the first learned setups,
  L0-b and L1-b: robotaxi policy only, seeded from demonstrations, then
  DQN (decided 2026-11-16), and the plan to build them.

**2026-11-16: for L0-b and L1-b, no tree search** (see
[l-b-experiments.md](./l-b-experiments.md)). The author asked whether MCTS
makes sense in an environment this stochastic, and chose a Q network seeded
from demonstrations and trained by DQN instead. The MCTS decisions below
stay recorded for the setups L0 and L1, and are reconsidered when those are
planned.

## Monte Carlo tree search (stated by the author, 2026-11-03)

1. Both learned policies are sampled using MCTS. At a given state, the
   search lets the agent judge whether the immediate turn is likely to lead
   to a good path to the destination.
2. **Search over a learned value function** (2026-11-03). The policy learns
   a value function. MCTS uses it to estimate the state-action value of
   each action from samples along the tree, explores with UCB1, and chooses
   the action at the current state that maximises utility.

3. **The tree is expanded over the static road map** (confirmed
   2026-11-03). The junction each turn leads to comes from the road map.
   The value function scores nodes, but does not supply those transitions.

4. **Shallow search** (2026-11-03). At a junction with only one sensible
   exit, that exit is taken without searching.
5. **PyTorch** (2026-11-03). The batched UCB1 search is written for the
   project in PyTorch.

### Agent's interpretation (proposal, awaiting the author's confirmation)

- **Travel times inside the search** come from observed congestion where it
  is visible, and from free-flow speeds (speed limits) elsewhere. Leaf
  nodes are scored by the learned value function.

## Open questions (nobody has decided)

- **Travel times inside the search.** The interpretation above needs
  confirmation.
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
