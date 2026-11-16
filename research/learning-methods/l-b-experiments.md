# L0-b and L1-b: learned robotaxis, scripted humans

The first learned setups. Humans keep the scripted human policy; only the
robotaxi policy is learned, without tunnels (L0-b) and with them (L1-b).
Where they sit among the setups: [../evaluation/comparisons.md](../evaluation/comparisons.md),
decision 5. Status: **decided by the author (2026-11-16); nothing built.**

## Decided by the author (2026-11-16)

1. **Setups L0-b and L1-b.** "We start with simpler experiments: L0-b and
   L1-b where the human policy is fixed with the same deterministic
   strategy and we only train the robotaxi policy."
2. **Seeded with Deep Q-learning from Demonstrations (DQfD),** from the
   scripted robotaxi policy: "we seed the robotaxi policy using deep q
   learning from demonstrations."
3. **Then DQN with a UCB1-style exploration policy:** "Then, we perform DQN
   using a UCB1 exploration policy", and "for RL I need an exploration
   policy, otherwise we aren't doing any learning."
4. **No tree search.** The author asked whether MCTS makes sense here
   ("The environment has high stochasticity/uncertainty") and proposed the
   Q network with DQN instead. The MCTS decisions in [index.md](./index.md)
   stay recorded for L0 and L1.
5. **Every robotaxi decision is learned, jointly, in one experiment:**
   turns at junctions (including tunnel use), accepting requests, and
   going to depots. "Why not also learn turns ... so that the robotaxis
   could learn their own pathfinding if more optimal", then "No I don't
   want to split the experiments."
6. **Observations as decided on 2026-11-03**
   ([../agent-interface/robotaxi-policy.md](../agent-interface/robotaxi-policy.md)),
   including the communicable states every robotaxi attends to. The author
   (2026-11-16) noted that city-wide traffic information can flow through
   them, so learned routing is not at an information disadvantage to the
   scripted routing by construction.

## Agent's interpretations (proposals, awaiting the author's confirmation)

- **UCB1 for a neural Q function: a Q-ensemble.** UCB1 needs visit counts
  per state and action, which do not exist for continuous states. The
  established neural form ([Chen et al. 2017](https://arxiv.org/abs/1706.01502)):
  several Q heads, each trained on its own bootstrap share of the replay
  data; a robotaxi takes the action with the highest mean plus c times the
  heads' spread, with c decaying over training. Evaluation runs act on the
  mean, with no exploration. Fallback if the ensemble misbehaves:
  ε-greedy.
- **DQfD as published** ([Hester et al. 2018](https://arxiv.org/abs/1704.03732)):
  one-step and n-step double-DQN losses plus a large-margin loss on
  demonstrations (margin 0.8, weights 1.0, 1.0 and L2 1e-5); demonstrations
  kept in a prioritized replay buffer (α 0.4, demonstration bonus 1.0) and
  never overwritten. L0-b learns from S0's decisions, L1-b from S1's.
- **Training the communicable state end to end.** Each robotaxi's Q values
  depend on the messages it attends to, so the DQfD and TD losses flow back
  into the senders' message encoders. Imitating scripted turns, which were
  chosen on city-wide congestion, pushes the messages to carry congestion;
  agreement with the scripted turns after pretraining measures how well
  that worked.
- **Decisions at irregular times (a semi-MDP).** Rewards between two
  decisions of a robotaxi are summed, and the target is discounted by
  γ^(elapsed seconds).
- **Variable action sets** (2-6 turns, a changing set of requests): the
  network scores each candidate action from its features, rather than
  having fixed output heads.
- **One network shared by all robotaxis,** trained as independent learners
  on all robotaxis' transitions; replay is flushed when the setup changes
  (training-schedule.md, replay proposal).
- **Rewards** as decided in [rewards.md](./rewards.md) (40-40-20 per
  robotaxi); the fare-to-cost ratio is still open there.

## Open questions (nobody has decided)

- **The conflict resolver under DQN.** Decided as a small transformer whose
  output is sampled and trained on the competing robotaxis' summed reward,
  which is a stochastic policy, not a Q function. Options: train it by
  policy gradient alongside DQN, or give the passenger to the competitor
  with the highest Q value for that acceptance.
- **Citywide request sets.** Decided: every free robotaxi observes every
  open request. With about 5,700 robotaxis and hundreds of open requests
  this is costly per acceptance round; scoring only the nearest K requests
  would bound it, but changes the decision.
- **How many training windows, and which.** Measured cost decides
  (below).

## Plan to build (agent's proposal, awaiting the author)

Costs on this session's 4 CPUs, from measured scripted runs (a full
robotaxi day 53-57 minutes, so a 2-hour window about 5 minutes); the
learned policy's own cost is an estimate until measured.

| Step | Work | Compute |
|---|---|---|
| 1. Log demonstrations | Record each scripted robotaxi decision as a learned action (turn, accept which request, go to depot, keep driving) with its observation, reward and next observation | One scripted day per setup: about 1 hour each |
| 2. Observations and actions as tensors | Own state, local congestion sensing, candidate actions, messages | - |
| 3. Q network | Shared encoder, attention over messages, candidate scorer, K heads | - |
| 4. Learned robotaxis in the simulator | Replace the scripted robotaxi decisions; humans stay scripted | - |
| 5. DQfD pretraining, then a check | Turn and acceptance agreement with the scripted policy; a greedy window close to S0/S1 | Hours, CPU or a Colab GPU |
| 6. DQN training | Windows from snapshots, Q-ensemble UCB exploration | Estimate 10-15 minutes per 2-hour window with the network: about 100 windows, 1 day per setup |
| 7. Evaluation | 10 evaluation days per setup, greedy | Estimate 1-1.5 hours per day: 20-30 hours for both |

Engineering is roughly a week for steps 1-5; compute for steps 6-7 about
three to four days, on this machine. The 10 evaluation days of H, S0 and
S1 (about 24 hours) can run meanwhile.
