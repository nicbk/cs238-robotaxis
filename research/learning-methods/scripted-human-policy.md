# Scripted human policy

A simple, fixed human policy used before any human policy is trained: in
the first full-day measurement run, and as the starting point of training
phase 1 ([training-schedule.md](./training-schedule.md)). Status:
**accepted by the author (2026-11-04: "this works").** Nothing here is
built yet.

## Accepted by the author (2026-11-04), as proposed by the agent

1. **Driving:** a human who drives takes the fastest route, with the same
   A* search and travel-time edge weights as the
   [scripted robotaxi policy](./scripted-robotaxi-policy.md).
2. **Accepting a robotaxi:** a human accepts the assigned robotaxi if its
   quoted pickup time (ETA) is within a fixed patience, and otherwise
   denies it and drives.
3. **Patience: 10 minutes** (the agent's suggested value, accepted with the
   rest). Fixed-patience models of this kind appear in the ride-hailing
   literature ([../simulation/model-design.md](../simulation/model-design.md),
   interpretations).

## Agent's interpretations (awaiting the author)

- **Cancelling while waiting:** the human cancels and drives if the
  robotaxi's updated ETA rises above the same 10-minute patience. Without
  this, a human never cancels, which the trip lifecycle allows.
- **No robotaxi assigned:** a human with no robotaxi assigned after 10
  minutes gives up and drives.

## Open questions (nobody has decided)

- Whether the scripted human's patience should vary between humans.
