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
- 2026-11-05: the H run was stopped at simulated 1 p.m. (wall 2,141 s):
  vehicles on the road 31,913 at 9 a.m. (identical to the probe, same
  seed), 25,358 at 10, then 42,518 at noon and 78,647 at 1 p.m., growing
  faster each hour. Cause found in the demand profile, not the simulator:
  the time-of-day correction makes 2-4 p.m. the busiest hours of the day
  (research/scenario-and-data/demand-fit.md, open questions). Clean stop
  confirmed: no routing workers left running. Nothing stored.
- 2026-11-05: AM check, setup H, 3:00-9:30 a.m. (`--day-hours 6.5
  --no-upload`, code 689dddf; stored locally under
  `data/results/full_day/81865b2b...`): 345,118 trips by car, 890 unfinished
  at 9:30; mean door-to-door 940 s (median 682 s), 865 s for requests at
  7 a.m. and 1,320 s at 8 a.m.; at most 42,036 vehicles on the road
  (8:28 a.m.). **CMP AM peak speeds: simulated 10.8 mph on 136 well-matched
  segments, against 14.4 measured in 2015 and 15.4 in 2025 (median ratio to
  2015: 0.73).** The simulated city is about a quarter slower than the
  real one at the AM peak's demand.
- 2026-11-05: demand corrected with the author (one car per party: 1.30M
  vehicle trips; measured count shape for the time of day). Speeds now
  within 2-13% of measured INRIX speeds from 3 to 10 a.m. (queue-simulator.md,
  gridlock diagnosis). Full-day H run relaunched on the corrected demand.
  Expected before launch: about 1.30M requests, all by car; busiest hours
  2-5 p.m. (98,000-111,000 requests per hour); vehicles on the road
  peaking in the afternoon; CMP speeds within about 15% of measured in
  both peaks (AM 15.4, PM measured 2025 mean); a few hundred to a few
  thousand trips unfinished. Stop if vehicles on the road keep growing for
  an hour after 6 p.m. while trips stop finishing.
- **2026-11-06: setup H complete** (launched at `e3b8bb0`, package tree
  `bb94c1ed`, clean; key `37413eceba825fec0fa6f285bb20c669dd9695d07e8e65da34ddec20bcd3e45f`;
  uploaded to the results repository). 1,303,128 requests, 1,302,157 by
  car, 971 with origin and destination at the same junction; 1,790 (0.14%)
  unfinished, 1,244 of them still on the road through the last hour of
  the finishing time (trapped in locked rings). Mean door-to-door 676 s
  (median 560 s): 521-538 s at night, 645 s for requests at 7-8 a.m.,
  855 and 908 s at 3-5 p.m. Peak 29,755 vehicles on the road at 4:25 p.m.
  **CMP speeds, 136 and 135 well-matched segments: AM simulated 14.6 mph
  against 14.4 measured in 2015 and 15.4 in 2025; PM 12.9 against 12.9
  (2015) and 14.0 (2025); median ratio to 2015 1.02 (AM) and 1.04 (PM).**
  Matches the expectations written before launch. Wall clock 4,041 s.
- 2026-11-06: S0 then S1 launched one after the other (same code as H).
  Expected before launch: the same 1.30M requests; 5,700 robotaxis
  serving roughly 3-4 trips each per busy hour (about 20,000 per hour at
  most), so most peak requests are denied (ETA above 10 minutes) and drive;
  more vehicles on the road than in H by the empty robotaxi kilometres;
  CMP speeds a little below H's. In S1, some robotaxi trips use the
  tunnels. Stop if vehicles on the road keep growing for an hour after
  6 p.m.
- 2026-11-06: the first S0 run was killed at simulated noon by a
  container restart (log in `data/diagnostics/full_day_S0_killed/`); its
  relaunch was stopped by the agent when the author decided humans drive at
  once if no robotaxi is free (scripted-human-policy.md, decision 4). Under
  the old rule about 12,000 humans waited for an assignment at 9 a.m.
  S0 and S1 relaunched on the new rule. Expectations as above, except that
  nobody waits for an assignment: humans either get a robotaxi, are
  quoted too long an ETA, or drive at once.
- 2026-11-06: **S0 complete** (code `c601e8c`; key `ef5f881d...`; uploaded).
  1,303,128 requests: 362,840 by robotaxi (28%), 938,856 by car (638,847
  quoted an ETA above 10 minutes, 293,213 with no robotaxi free, 6,796
  cancelled); 8,077 unfinished (7,321 vehicles still on the road at the
  end); mean door-to-door 886 s (H: 676 s), mean robotaxi wait 291 s; peak
  38,302 vehicles on the road at 4:35 p.m. CMP: AM 14.2 mph (H 14.6), PM
  10.2 mph (H 12.9; measured 12.9 in 2015, 14.0 in 2025). Wall clock
  7,830 s, 5,585 s of it routing.
- 2026-11-06: **S1 stopped at simulated 6 p.m.** (wall 5,842 s): vehicles
  on the road grew from 25,911 at 3 p.m. to 89,354 at 6 p.m., about 7,000
  per 15 minutes, still growing as demand fell; S0 had 33,181 at 6 p.m.
  Stopped by the agent per the criterion written before launch. Nothing
  stored; log in `data/diagnostics/full_day_S1_stopped/`. To diagnose with
  the gridlock probe (S1 to 5:30 p.m.).
- 2026-11-06: **H rerun on the S0/S1 code** (`c601e8c`; key `344a08ab...`;
  uploaded): its summary is identical to the first H run except for the new
  `no_robotaxi_free` count (0), so H, S0 and the coming S1 share one code
  version. Wall clock about 4,980 s (shared CPU with the S0 video).
- 2026-11-06: **S1 gridlock diagnosed** (`gridlock_probe.py S1 17.5`, code
  `c601e8c`; outputs in `data/diagnostics/gridlock/S1_17.5/`). The day runs
  like S0 until about 1 p.m.; from 2:30 p.m. queues behind full segments
  grow (1,633 at 2:30, 9,107 at 4, 40,253 at 5:30) and rings follow (largest
  4 segments at 1 p.m., 39 at 5:30). At 5:30 p.m. 59,324 vehicles are
  queued, 34% of them within 1 km of a portal (17% of junctions are), almost
  all near the two downtown portals: 10,212 within 1 km of Kearny (Market),
  7,219 of Van Ness; the four western portals have under 350 each. The
  only blocked ramp is the inbound exit at Kearny (a two-way stop): 20
  robotaxis on it and 78 queued in the tunnel behind it, median wait
  2,331 s, all because the streets past the Kearny/Market junction are full.
  Reading (agent's): the jam starts on the downtown grid, where the tunnel
  delivers robotaxis at two points, and spreads as spillback rings; the
  tunnel's end is trapped behind it. Routing does see a stuck segment (its
  estimate rises to at least the oldest queued vehicle's time). Not decided
  what to change.
- 2026-11-11: three fixes from the S1 diagnosis (author: "fix these
  three"): lane counts filled along streets, every portal signalled,
  locked rings released (road-network.md decisions 5-6, queue-simulator.md
  decision 8). S1, S0 and H relaunched in that order on the same code.
  Expected before launch: S1 builds queues in the 3-5 p.m. peak and drains
  after 6 p.m. instead of growing; fewer vehicles left on the road at the
  end in all three (H had 1,244, S0 7,321); some ring releases counted in
  each summary. Stop if vehicles on the road keep growing for an hour after
  6 p.m.
- 2026-11-11: **S1 complete on the three fixes** (code `751c3f9`, package
  tree `242e74db`; key `c6727e68...`; uploaded). 1,303,128 requests:
  424,877 by robotaxi (33%), 55,821 of them through a tunnel; 877,280 by
  car (435,870 quoted an ETA above 10 minutes, 435,828 with no robotaxi
  free, 5,582 cancelled); **0 unfinished**, every robotaxi home at 3:33
  a.m.; 57 vehicles moved by ring release all day. Mean door-to-door 764 s
  (median 676 s), mean robotaxi wait 289 s; peak 30,294 vehicles on the
  road at 4:20 p.m. CMP: AM 14.5 mph, PM 13.2 mph (measured 2015: 14.4 and
  13.0; 2025: 15.4 and 14.0). Wall clock 6,258 s, 4,339 s of it routing.
  S0 was then killed by a container restart one simulated hour in and
  relaunched, followed by H.
- 2026-11-12: **H, S0 and S1 complete on one code version** (package tree
  `242e74db`, after the three fixes; all uploaded to the results
  repository; no trip unfinished in any of them):

  | Setup | By robotaxi | Mean / median door-to-door | Robotaxi wait | Tunnel trips | CMP AM / PM mph | Peak on road | Ring releases | Wall clock |
  |---|---|---|---|---|---|---|---|---|
  | H (`2cb85846`) | 0 | 658 / 552 s | - | 0 | 14.6 / 13.4 | 27,105 | 32 | 3,257 s |
  | S0 (`c1a6d73c`) | 405,674 (31%) | 791 / 686 s | 290 s | 0 | 14.2 / 12.8 | 31,356 | 37 | 6,099 s |
  | S1 (`c6727e68`) | 424,877 (33%) | 764 / 676 s | 289 s | 55,821 | 14.5 / 13.2 | 30,294 | 57 | 6,258 s |

  Measured CMP speeds: AM 14.4 (2015) and 15.4 (2025), PM 13.0 and 14.0.
  One evaluation day each (day 0): preliminary, no spread yet.
  **Acceptance:** met except "peak memory measured": the run record does
  not capture peak memory. Status stays In progress until it does.
