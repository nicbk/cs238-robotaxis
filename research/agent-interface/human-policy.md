# Human policy

One learned policy, shared by every human. Nothing here is built yet.

## Stated by the author (2026-11-03)

1. **Objective:** each human minimises their own total travel time.
2. **Decisions, executed jointly by one policy:**
   1. whether to accept or deny the robotaxi, given its initial ETA;
   2. while waiting, whether to cancel the reservation;
   3. when driving their own car, which turn to take at each junction.
3. **Observations:**
   - the robotaxi's ETA, which updates as the robotaxi travels, so the
     policy can learn to deal with ETAs that stop improving because of
     congestion;
   - nearby congestion and the turns available at a junction (shared with
     the robotaxi policy, see [index.md](./index.md));
   - the straight-line (Euclidean) distance to the destination, as a
     heuristic for the general search direction. The intent (stated
     earlier the same day) is that the policy has the same information at
     every step as a heuristic search such as A*.
4. **No communicable state.** Humans do not exchange messages, unlike
   robotaxis.
5. **Surface streets only.** A human's car cannot use the tunnels. This is
   why the human policy is separate from the robotaxi policy.
6. **Sampled using MCTS** for turn decisions.
7. **ETA definition** (while robotaxis run the scripted policy): the cost
   of the robotaxi's A* shortest path from its position to the human, with
   edge weights from average segment speeds. See
   [../learning-methods/scripted-robotaxi-policy.md](../learning-methods/scripted-robotaxi-policy.md).

## Agent's interpretations (proposals, awaiting the author's confirmation)

- **The total travel time** runs from the human's spawn to their arrival at
  the destination. It includes waiting for a robotaxi, waiting that ends in
  a cancellation, and driving.
- **ETA history** is kept as a fixed window of recent ETA values or as a
  recurrent state, so the policy can see whether the ETA is stalling.

## Open questions (nobody has decided)

- **ETA once robotaxis are learned.** A learned robotaxi does not compute
  A*. Does the human still see the A* path cost from the robotaxi to the
  human, computed by the simulator as an "ETA service", even though the
  robotaxi may not follow that path? If so, the ETA becomes biased by how
  learned robotaxis actually drive. The human retraining phase (see
  [../learning-methods/training-schedule.md](../learning-methods/training-schedule.md))
  can learn to correct for that.
- **Waiting with no robotaxi assigned.** In the scripted policy a human may
  wait because no robotaxi is available, and with learned robotaxis, until
  one accepts. What ETA does the human see then, and can they cancel during
  that time?
- **When the initial accept/deny happens with learned robotaxis.** A
  robotaxi accepting moves the human straight to the waiting phase. Does
  the human then still get an accept/deny decision on the first ETA?
