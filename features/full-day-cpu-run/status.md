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
