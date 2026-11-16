# Evaluation

How results are measured and compared: what is measured, which
configurations are compared, which simulated days and seeds are used, and
how a difference is judged. Status: **decided by the author
(2026-11-04).** Small open items are listed in each document.

Binding context:
- the author's proposal measures "average transit times between popular
  routes at different times of day (e.g. average inbound Financial
  District travel times for arrivals at 9 AM or average travel time from
  Financial District to Inner Richmond over the whole day)"
  ([../../high-level-research/](../../high-level-research/DESIGN.md));
- evaluation runs whole days; training uses 1–2 hour windows
  ([../learning-methods/training-schedule.md](../learning-methods/training-schedule.md), item 7);
- the comparison without tunnels runs the same training schedule on a
  network without tunnels (same document, interpretation), with normal
  signal timing at the six portal junctions
  ([../scenario-and-data/signal-timing.md](../scenario-and-data/signal-timing.md), decision 4);
- AGENTS.md, "A result is only as good as its record" and "Change one
  thing per comparison".

## Documents

- [metrics.md](./metrics.md): what is measured, on which routes, and the
  check of the simulator against measured SF speeds.
- [comparisons.md](./comparisons.md): the configurations compared, and
  which policies each uses.
- [days-seeds-and-statistics.md](./days-seeds-and-statistics.md):
  training and evaluation days kept apart, the number of days and
  training runs, and how a difference is judged.
- [midpoint-facts.md](./midpoint-facts.md): fact sheet for the midpoint
  report (2026-11-16): setup and every setting with its source, and the
  baseline results of H, S0 and S1 on evaluation day 0.
