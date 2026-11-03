# Scripted robotaxi policy

A simple, deterministic robotaxi policy used while the human policy is
first trained (phase 1 of
[training-schedule.md](./training-schedule.md)). Nothing here is built yet.

## Stated by the author (2026-11-03)

1. **Start of day.** Robotaxis start in their depots (storage facilities).
2. **Assignment.** When a human requests a ride, either:
   - the nearest robotaxi is assigned; or
   - if the nearest depot *that has an idle robotaxi* is closer to the
     human, a robotaxi leaves that depot to serve the human (clarified
     2026-11-03);
   - otherwise, if no depot has an idle robotaxi, the human must wait for a
     robotaxi to become available.
3. **Routing.** The robotaxi follows an exact A* shortest path, computed
   with the Euclidean distance heuristic. Edge weights take into account
   the average vehicle speed along each segment, to approximate congestion.
4. **ETA.** The ETA the human sees is the cost of that shortest path from
   the robotaxi's position to the human. It updates as the robotaxi
   travels along the path.

## Agent's interpretations (proposals, awaiting the author's confirmation)

- **"Nearest robotaxi" means the nearest free one,** neither carrying nor
  committed to a passenger.
- **"Nearest" is straight-line distance.** The alternative is A* travel
  time, which is more accurate but costs a search per candidate robotaxi.
- **Edge weights are travel times:** segment length divided by the current
  average speed on that segment. The straight-line heuristic must then
  also be a time: the distance divided by the highest speed on the
  network. That way it never overestimates, and A* still returns the exact
  shortest path.
- **Paths are recomputed** as congestion changes, at least whenever the
  robotaxi reaches a junction. Otherwise the ETA would update only through
  the robotaxi moving, not through changing congestion.

## Open questions (nobody has decided)

- **Waiting humans.** When a robotaxi becomes available, which waiting
  human does it serve: the longest waiting, or the nearest?
- **After a drop-off.** A learned robotaxi keeps driving and can choose to
  return to a depot (see
  [../agent-interface/robotaxi-policy.md](../agent-interface/robotaxi-policy.md),
  item 11). The scripted policy still needs a rule: return to the nearest
  depot, or wait in place until assigned?
- **This policy is also the natural baseline** for the learned robotaxi
  policy (see
  [../agent-interface/robotaxi-policy.md](../agent-interface/robotaxi-policy.md)
  on the information gap between them).
