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
   for cost and the open question of how windows start.

## Agent's interpretations (proposals, awaiting the author's confirmation)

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
- **Seeds and held-out evaluation days.** These are decided under
  `evaluation/`.
