# Full-day CPU run: status

**In progress (2026-11-05).**

## Log

- 2026-11-04: planned with the author.
- 2026-11-05: the author said to go ahead ("yes") with the tunnels switch,
  the CMP speed comparison, a 3-hour wall-clock limit per run, and storage
  in the results repository.
- Built: a `tunnels` switch in the network build (`NO_TUNNELS`: setups H and
  S0); `evaluation/cmp_speeds.py`, matching the 245 CMP segments (geometry
  from the SFCTA API behind cmp.sfcta.org) to network segments: CMP lines are
  drawn from their 'to' end and about 24 m off the centreline, so they are
  reversed and matched within 40 m; 151 of the 229 non-freeway segments
  match between 0.8 and 1.2 of their length, and those are the headline
  comparison; `experiments/full_day.py` (one command per setup, hard stop,
  cached by key, uploaded to the private results repository).
- Trial, setup H, 3:00-3:30 a.m. (uncommitted code, uploaded as a dirty
  run): 384 trips, all by car; mean door-to-door 481 s (median 407 s); at
  most 135 cars on the road; 29 s of wall clock. As expected.
- 2026-11-05: the first full-day H run was stopped at simulated 5:45 a.m.
  (slowed by thread oversubscription; gridlock then seen in the S1 video).
  The gridlock was diagnosed and fixed with the author (all-way stops per
  approach, divided intersections merged; research/simulation/
  queue-simulator.md).
- 2026-11-05, 18:22 UTC: full-day H run relaunched at commit `eaf65a5`
  (clean tree), 2 torch threads, 3 h wall limit. Expected before launch:
  about 1.73M requests, all by car; on-road vehicles peaking around 8:30
  a.m. (about 40,000 travelling plus queued, as in the 9:30 probe) and again
  in the PM peak (4:30-6:30 p.m., 13.4% of trips); queues draining after
  each peak; a few thousand trips unfinished (vehicles trapped in the small
  locked rings); mean door-to-door 10-20 min; CMP speeds the same order as
  the measured 2015 means (AM 16.7, PM 14.9 mph). Stop if on-road vehicles
  keep growing for an hour after a peak while trips stop finishing.
