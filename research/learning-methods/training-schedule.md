# Training schedule

Training alternates between the two policies, freezing one while the other
learns. Nothing here is built yet.

## Stated by the author (2026-11-03)

1. **Phase 1, human.** Robotaxis run the
   [scripted policy](./scripted-robotaxi-policy.md). The human policy is
   trained over a broad training phase to minimise each human's own total
   travel time. It acts jointly on whether to accept or deny a robotaxi
   given its initial ETA, whether to cancel while waiting, and which turns
   to take at junctions.
2. **Phase 2, robotaxi.** The human policy is fixed. The robotaxi policy is
   trained, running simultaneously for all robotaxis on the road.
3. **Phase 3, human.** The human policy is trained once more, with the
   robotaxi policy frozen.
4. **Phase 4, robotaxi.** The robotaxi policy is trained once more, with
   the human policy frozen.
5. **The goal is a pair of policies that perform well enough**
   (2026-11-03), not a proven equilibrium.
6. Phase 1 relies on every human owning a car (see
   [../simulation/model-design.md](../simulation/model-design.md), item 12).
7. **Training episodes are 1–2 hour windows** of a full-city simulation,
   sampled across the day. Evaluation runs whole days (2026-11-03). See
   [../compute-infrastructure/index.md](../compute-infrastructure/index.md)
   for cost.
8. **Windows start from snapshots** (2026-11-03, the author chose option
   (b)). Once per training phase, the whole day is run with the current
   policies, and the simulator state is saved at the window start times.
   Training windows start from those snapshots. The snapshots are
   refreshed each phase as the policies change.
9. **Replay buffer** (author's question, 2026-11-03): can the snapshot run
   double as a replay buffer, as used in DQN to break temporal
   correlations? See the agent's proposal below.

## Agent's interpretations (proposals, awaiting the author's confirmation)

- **Replay buffer (answer to item 9): yes, with three conditions.**
  - *Store transitions, not snapshots.* A snapshot is a start state for a
    window. A replay buffer holds decision-level transitions: observation,
    action, reward, next observation. The snapshot run and every training
    window can log transitions into the buffer as a by-product. A full day
    holds 1–2.5 × 10⁸ decisions, so only a sample is kept.
  - *Flush the buffer at each phase boundary.* In multi-agent learning,
    replayed data goes stale because the other agents' policies have since
    changed ([Foerster et al., ICML 2017](https://arxiv.org/abs/1702.08887)).
    Within one phase the other population is frozen, so its behaviour in
    the buffer stays current. Across phases it does not, so the buffer is
    emptied when a phase ends.
  - *The learning target must allow old data.* Replayed transitions come
    from earlier versions of the learning policy itself. A Q-learning-style
    target (value of a state and action, bootstrapped from the next state)
    is off-policy and can use them, as in DQN
    ([Mnih et al., Nature 2015](https://www.nature.com/articles/nature14236)).
    A target that only values states, learned from the policy's own
    returns, is biased by old data, so it would need a short buffer.
  - Sampling windows from different times of day, and transitions from
    many vehicles and windows, already breaks most temporal correlation.

- **The scheme is alternating best response.** Each phase trains one
  population to respond well to the other's frozen policy.
- **Every phase uses the same demand model and tunnel layout.** The
  no-tunnel comparison runs the same schedule on a network without
  tunnels.

## Open questions (nobody has decided)

- **Checking each phase.** Alternating training is not guaranteed to
  settle, so each phase's result is measured on the same evaluation
  scenarios. That shows whether phases 3 and 4 still improve things, and
  catches a phase that makes them worse. What counts as "well enough" is
  not yet stated.
- **Which policies are compared at the end.** For example: humans only (all
  drive), scripted robotaxis, and learned robotaxis, each with and without
  tunnels. Which human policy is used in each comparison?
- **Training budget per phase** (simulated days, wall-clock, cost).
- **Buffer size and sampling,** and whether the value function is a
  state-action value (which suits replay).
- **Seeds and held-out evaluation days.** These are decided under
  `evaluation/`.
