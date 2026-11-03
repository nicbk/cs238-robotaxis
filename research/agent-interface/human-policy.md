# Human policy

One learned policy, shared by every human. Nothing here is built yet.

## Stated by the author (2026-11-03)

1. **Objective:** each human minimises their own total travel time.
2. **Decisions, executed jointly by one policy:**
   1. whether to accept or deny the robotaxi, given its initial ETA;
   2. whether to cancel the request. It can cancel while no robotaxi has
      accepted them (2026-11-03). Whether it can also cancel after
      accepting is an open question (see below);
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
8. **ETA with learned robotaxis** (2026-11-03): the simulator continues to
   report the A* path cost from the robotaxi to the human, even though a
   learned robotaxi does not follow A*.
9. **Accept or deny happens immediately** (2026-11-03): the human decides
   on the same time step that the robotaxi accepts the passenger, given the
   initial ETA.

## Agent's interpretations (proposals, awaiting the author's confirmation)

- **The total travel time** runs from the human's spawn to their arrival at
  the destination. It includes waiting for a robotaxi, waiting that ends in
  a cancellation, and driving.
- **ETA history** is kept as a fixed window of recent ETA values or as a
  recurrent state, so the policy can see whether the ETA is stalling.

## Open questions (nobody has decided)

- **ETA bias with learned robotaxis.** Under item 8, the reported ETA no
  longer matches how the robotaxi actually drives. Phase 3 of
  [../learning-methods/training-schedule.md](../learning-methods/training-schedule.md)
  retrains the human policy, and can learn how far to trust it.
- **Cancelling after accepting.** Two statements conflict. See
  [../simulation/model-design.md](../simulation/model-design.md), open
  questions. If cancelling stops at acceptance, the stalling-ETA
  observation (item 3) can only inform the accept/deny decision. It would
  no longer inform a later cancel.
- **ETA while no robotaxi has accepted.** What does the human observe while
  waiting unassigned: nothing, the time waited so far, or an estimate?
