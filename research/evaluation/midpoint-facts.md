# Midpoint fact sheet (2026-11-16)

Facts for the author's midpoint report: the simulation setup, every
numeric setting with where it is set and where it came from, and the
baseline results so far. Tables and terse bullets only; the report's prose
is the author's (AGENTS.md, "Graded writing is the author's own").

Labels in the *Source* column:
- **decided** means a decision recorded under the author's name, with the
  document that records it;
- **agent, awaiting review** means a value nobody has decided;
- **data** means measured from a named dataset.

Every source is in [../sources.md](../sources.md). The baseline numbers are
recomputed by [evidence/midpoint_numbers.py](./evidence/midpoint_numbers.py).

## 1. Setups compared so far

| Setup | Network | Humans | Robotaxis |
|---|---|---|---|
| H | surface only | everyone drives (no robotaxis) | none |
| S0 | surface only | scripted | 5,700, scripted |
| S1 | surface + Geary/19th Ave tunnel | scripted | 5,700, scripted, may use the tunnel |

Defined in [comparisons.md](./comparisons.md), decisions 1-5. The learned
setups (L0/L1, L0-b/L1-b) are not built.

## 2. Road network

Built by `src/cs238_robotaxis/network/build.py` from `network/config.py`.

| Item | Value | Set in | Source |
|---|---|---|---|
| Road graph | OpenStreetMap, BBBike San Francisco extract, inside city limits | `network/sources.py` | data: [BBBike](https://download.bbbike.org/osm/bbbike/SanFrancisco/); [road-network.md](../simulation/road-network.md) |
| Road types kept | OSMnx "drive" types without motorway/motorway_link (freeways excluded) | `network/config.py:65` | decided: road-network.md 2 |
| Junction merge | junctions within 30 m become one (divided intersections) | `network/config.py:83` | decided: road-network.md 4; 30 m is agent, awaiting review (covers 97% of inner segments) |
| Lanes | OSM tag; untagged stretches take their street's count; else 1 per direction | `network/config.py:85`, `network/lanes.py` | decided: road-network.md 1 and 5 |
| Speed limits | SFMTA per-segment limits, matched within 15 m and 30°; 25 mph default | `network/config.py:88-96` | data: SFMTA speed limits (DataSF 3t7b-gebn); 25 mph is California's business/residence default; match tolerances are agent, awaiting review |
| Signals | SFMTA signal inventory, attached to junctions within 30 m | `network/config.py:99-107` | data: SFMTA signals (DataSF ybh5-27n2); 30 m is agent's proposal |
| Portal signal join | a portal without a signal joins the nearest signal within 50 m | `network/config.py:113` | decided: road-network.md 6; 50 m is agent, awaiting review |
| Stop signs | SFMTA stop signs, within 30 m and 45° of an approach | `network/config.py:118-119` | data: SFMTA stop signs (DataSF 4542-gpa3); decided: stop-control.md 1; tolerances are agent's |
| One-way streets | followed (OSM one-way flag) | network build | decided: road-network.md |
| Size, S1 network | 7,781 junctions; 23,679 surface segments (3,050.8 km); 1,242 signals; 1,863 all-way and 1,937 two-way stop junctions | measured | road-network.md (stop counts); evidence script (rest) |

### Tunnel (S1 only)

| Item | Value | Set in | Source |
|---|---|---|---|
| Corridor | Geary Blvd / 19th Ave, twin one-way tunnels, one lane each way, robotaxi-only, no signals inside | `network/tunnels.py`, `network/config.py:32` | decided: [tunnel-layout.md](../scenario-and-data/tunnel-layout.md) 1, 5, 6, 8 |
| Portals (6, west/south to east) | 19th Ave at Holloway; 19th Ave at Noriega; Geary at Park Presidio; Geary at Masonic; Geary at Van Ness; Geary at Kearny (Market) | `network/config.py:32-39` | decided: tunnel-layout.md 3 |
| Tunnel length | 10 segments, 25.5 km in total (both directions); 20 ramp segments, 3.0 km | measured | evidence script |
| Tunnel speed | 35 mph | `network/config.py:126` | decided: tunnel-layout.md 2 |
| Minimum headway | 1.0 s (3,600 veh/h per lane) | `network/config.py:127` | decided: tunnel-layout.md 4 ("one second works") |
| Ramps | 150 m at 25 mph | `network/config.py:130-131` | agent, placeholder (open question in tunnel-layout.md) |
| Merge rule | tunnel traffic first; ramp vehicles take the remaining capacity | simulator | decided: [queue-simulator.md](../simulation/queue-simulator.md) 4 |
| Portal signal priority | corridor phase +10 s, cross phase −10 s (min 20 s); off in S0/H | `simulation/config.py:29-31` | decided: [signal-timing.md](../scenario-and-data/signal-timing.md) 2, 4; the 10 s and 20 s are agent's interpretation |

### Depots and fleet

| Item | Value | Set in | Source |
|---|---|---|---|
| Depots (6) | Toland St, Bayview (real Waymo); 14th St at Folsom, Mission (real site, the exact address is unknown); Balboa/25th Ave, Richmond; Taraval/30th Ave, Sunset; Lombard/Fillmore, Marina; Mission/Geneva, Excelsior (four hypothetical) | `network/config.py:44-56` | decided: [depots.md](../scenario-and-data/depots.md) 1; hypothetical locations are agent, awaiting review |
| Fleet | 5,700 robotaxis | `policies/scripted_day.py:70` | decided: [fleet-size.md](../scenario-and-data/fleet-size.md) 1; matches SFCTA *TNCs Today* (2016): ">5,700 ride-hail vehicles ... during the peak period" |
| Start-of-day split | proportional to early-morning demand nearest each depot (100,000 samples) | `policies/scripted_day.py:76`, `depot_split` | decided: depots.md 2; sample count is agent's |

## 3. Demand

Built by `src/cs238_robotaxis/demand/build.py` (`DemandFitConfig`, lines 42-68).

| Item | Value | Source |
|---|---|---|
| Person trips by car, intra-SF, typical weekday | 1,495,485 drive + 235,325 Uber/Lyft | data: SFCTA ConnectSF Trip Patterns, 2015 base year (SF-CHAMP assumed, not named on the page); decided: [demand-fit.md](../scenario-and-data/demand-fit.md) 1-2 |
| People per vehicle trip | 1.337 (private car), 1.276 (ride-hail) | data: 2017 NHTS, Bay Area households, Tue-Thu (5,297 and 73 trips); decided: demand-fit.md 7; the measure is agent's, awaiting review |
| Vehicle trips per day | 1,302,962 expected; 1,303,128 sampled on eval day 0 | demand-fit.md 7 |
| Time of day | 7-9 a.m. = 12.1% and 4:30-6:30 p.m. = 13.4% of the day; the other 74.5% follows Ohio DOT's weekday hourly shape on urban principal arterials (2019-2021) | data: SFCTA CMP 2025 mid-block counts (29 locations); Ohio DOT; decided: demand-fit.md 4 (Ohio as source is agent, awaiting review) |
| Hourly requests (fit) | 79,193 at 7-8 a.m.; busiest hour 3-4 p.m., 111,339 (8.5%) | demand-fit.md 4 |
| Arrivals | Poisson per 1 s step, rate piecewise linear through hourly values | demand-fit.md (agent's interpolation proposal) |
| Space | Gaussian mixtures over origins and origin-dependent destinations per period; ride-hail pickups/drop-offs per TAZ (SFCTA *TNCs Today*) reweighted to the 12 SF districts | decided: demand-fit.md 5-6 |
| Mixture fitting | component candidates (8, 16, 32, 64), 150,000 points per fit, 20% held out, 25 m land raster | agent, awaiting review (`demand/build.py:64-67`) |
| Periods | the SF model's five periods, interpolated | decided: demand-fit.md 3 |
| Trip ends | snapped to the nearest surface junction | decided: [scripted-routing-and-trips.md](../learning-methods/scripted-routing-and-trips.md) 4 |
| Scope | trips inside SF only; no transit, walk or bike; every human owns a car | [model-design.md](../simulation/model-design.md) |

## 4. Queue simulator

`src/cs238_robotaxis/simulation/config.py` (`SimulationConfig`). Design:
[queue-simulator.md](../simulation/queue-simulator.md).

| Item | Value | Line | Source |
|---|---|---|---|
| Model | travel at the speed limit, then queue per exit movement; storage per segment; spillback | - | decided: queue-simulator.md 1-2 |
| Time step | 1 s | 15 | decided: queue-simulator.md 5 |
| Saturation flow | 1,800 veh/h/lane on green | 18 | decided: signal-timing.md 1; FHWA *Traffic Signal Timing Manual* (2008) planning value |
| Jam spacing (storage) | 7.5 m per vehicle per lane | 20 | decided: queue-simulator.md 1 |
| Signal cycle | 60 s, fixed-time, two phases | 22 | decided: signal-timing.md 1 (FHWA manual) |
| Lost time per phase | 4 s | 23 | decided: signal-timing.md 1 (FHWA manual) |
| Phase length | 24-36 s, split by lane count | 24-25 | decided range 22-36 s green; 24-36 s phase is agent's interpretation |
| Phase axis tolerance | 45° | 26 | open question |
| Signal offsets | uniform in [0, 60) s, own seeded generator | 52 | decided: signal-timing.md 1 |
| All-way stop headways | 3.9, 4.7, 5.8, 7.0 s for 1, 2, 3, 4+ occupied approaches; each approach discharges on its own | 34 | HCM 7 base values (via NCHRP guide); decided: stop-control.md 2, queue-simulator.md 6 |
| Two-way stop (critical, follow-up) | left (7.1, 3.5) s; through (6.5, 4.0) s; right (6.2, 3.3) s; capacity c = v·e^(−v·t_c/3600)/(1 − e^(−v·t_f/3600)) | 37-39 | HCM base values (HCS report, Ohio DOT appendix); decided: stop-control.md |
| Major-flow average (two-way stops) | 60 s time constant | 41 | open question |
| Travel-time estimate for routing | moving average, 300 s time constant | 44 | agent, scripted-routing-and-trips.md (open) |
| Locked-ring release | a ring of full segments with no departure for 60 s turns by one place | 49 | decided: queue-simulator.md 8 (mechanism and 60 s are agent's, after SUMO's advice; awaiting review) |
| Check against UXsim 1.15.1 | 900/h one lane: 150.0 vs 152.0 s; 2,700/h into a 2-to-1 bottleneck: 300.8 vs 302.4 s | - | queue-simulator.md, "Built and measured" |

## 5. Scripted policies

`src/cs238_robotaxis/policies/scripted_day.py` (`DayConfig`, lines 67-83).

| Item | Value | Line | Source |
|---|---|---|---|
| Human: accept a robotaxi | if quoted ETA ≤ patience | - | decided: [scripted-human-policy.md](../learning-methods/scripted-human-policy.md) 2 |
| Human: patience | 600 s (10 min) | 71 | agent's value, accepted by the author (scripted-human-policy.md 3) |
| Human: no robotaxi free | drives at once | - | decided: scripted-human-policy.md 4 |
| Human: cancel | drives if the updated ETA rises above 600 s | - | agent's interpretation, awaiting review |
| Human: driving | fastest route on current estimates (surface only) | - | decided: scripted-human-policy.md 1 |
| Robotaxi: assignment | each step, waiting requests in request order; nearest free robotaxi on the road by straight line, unless the nearest depot with an idle robotaxi is closer | - | decided: [scripted-robotaxi-policy.md](../learning-methods/scripted-robotaxi-policy.md) 2; ordering is agent's (scripted-routing-and-trips.md) |
| Robotaxi: routing | exact fastest route: Dijkstra next-turn tables on current segment estimates (same answer as A*) | - | decided: scripted-robotaxi-policy.md 3, scripted-routing-and-trips.md 1 |
| Route refresh | every 300 s (5 simulated min) | 72 | decided: scripted-routing-and-trips.md 2 |
| ETA quoted | remaining time on current segment + table time to pickup | - | agent's interpretation |
| After drop-off | return to nearest depot; assignable on the way | - | decided: scripted-robotaxi-policy.md 5 |
| Request lookahead (speed only) | 60 s; results unchanged | 54 | [compute-infrastructure](../compute-infrastructure/index.md), speed-ups |

## 6. Evaluation protocol

| Item | Value | Source |
|---|---|---|
| Day | 3:00 a.m. to 3:00 a.m., then at most 2 h (`finish_s` 7,200, `scripted_day.py:74`) for trips to finish | decided: [metrics.md](./metrics.md) 5 |
| Metric | door-to-door time per trip (request to arrival); means by request hour; five routes R1-R5 decided but not yet reported | decided: metrics.md 1-2, 5 |
| Days | evaluation day 0 only so far, of the 10 decided; same demand seed in every setup, so comparisons are paired (common random numbers) | decided: [days-seeds-and-statistics.md](./days-seeds-and-statistics.md) 1-2 |
| Seeds | `day_seed(0, "eval", 0)` = 4406537298938828558 (SHA-256 of `0/demand/eval/0`); `train/` and `eval/` namespaces kept apart | `demand/seeds.py:15` |
| Statistics decided (not yet applicable) | 95% paired bootstrap intervals over 10 days; Holm-Bonferroni across routes | days-seeds-and-statistics.md, metrics.md |
| Realism check | simulated CMP peak speeds against SFCTA CMP measurements (136 well-matched segments) | decided: metrics.md 3 |
| Code version of baselines | package tree `242e74db` (clean); torch 2.15.0+cpu, numpy 2.5.4, scipy 1.18.1, pandas 3.1.0, Python 3.12.3, 4 CPUs | `record.json` of each run |

## 7. Baseline results (evaluation day 0, one day, one seed: preliminary)

Run keys: H `2cb85846`, S0 `c1a6d73c`, S1 `c6727e68`. They are in the
results repository and under `data/results/full_day/`. The speed-up reruns
(`8c1d06ae`, `4c147853`, `55ddf0cf`) gave identical trip ledgers.

### Headline

| | H | S0 | S1 |
|---|---|---|---|
| Requests | 1,303,128 | 1,303,128 | 1,303,128 |
| By robotaxi | 0 | 405,674 (31.1%) | 424,877 (32.6%) |
| By car | 1,302,157 | 896,483 | 877,280 |
| Quoted ETA > 10 min (drove) | - | 426,514 | 435,870 |
| No robotaxi free (drove) | - | 464,419 | 435,828 |
| Cancelled | - | 5,550 | 5,582 |
| Unfinished | 0 | 0 | 0 |
| Mean / median door-to-door | 658 / 552 s | 791 / 686 s | 764 / 676 s |
| Mean robotaxi wait | - | 290 s | 289 s |
| Trips through the tunnel | 0 | 0 | 55,821 |
| Peak vehicles on the road | 27,105 (4:23 p.m.) | 31,356 (4:25 p.m.) | 30,294 (4:20 p.m.) |
| Locked-ring releases | 32 | 37 | 57 |
| Wall clock (after speed-ups) | 1,980 s | 3,164 s | 3,431 s |

### Realism: CMP peak speeds (mph, 136 well-matched segments)

| | Simulated H | S0 | S1 | Measured 2015 | Measured 2025 |
|---|---|---|---|---|---|
| AM peak | 14.6 | 14.2 | 14.5 | 14.4 | 15.4 |
| PM peak | 13.4 | 12.8 | 13.2 | 13.0 | 14.0 |

Median simulated/2015 ratio, H: 1.03 (AM), 1.07 (PM). Source: SFCTA CMP
2015 speeds API and CMP 2025 attachments A1-1/A1-2.

### Why S0 and S1 are slower than H (paired by trip)

| Contribution to the all-trip mean | S0 | S1 |
|---|---|---|
| Gap to H | +133.8 s | +106.1 s |
| Robotaxi passengers' wait for pickup | +90.2 s | +94.1 s |
| Robotaxi ride vs the same trip driven in H | +11.8 s | −3.0 s |
| Car trips slowed by extra traffic | +31.8 s (725.3 vs 679.0 s each) | +14.9 s (702.0 vs 679.8 s each) |

- Robotaxi trips: S0 wait 289.8 + ride 648.0 s, against 610.3 s to drive
  the same trips in H. S1 wait 288.7 + ride 602.7 s, against 611.8 s.
- Robotaxi door-to-door faster than driving the same trip in H: 3.0% of
  trips (S0), 7.3% (S1). Ride alone faster: 36.5% (S0), 45.5% (S1).

### Effect of the tunnel (S1 against S0)

- All-trip mean: **−27.7 s (−3.5%)**. S1 is faster in every hour, by
  10-65 s; the largest gap, −65 s, is at 4 p.m.
- Robotaxi trips served: +19,203 (+4.7%).
- Car trips: 702.0 against 725.3 s each, because less traffic is on the
  surface.
- The 55,821 tunnel trips: wait 303 s, ride 872 s, against 1,097 s to drive
  them in H. The ride is faster for 86% of them.
- The 31,851 of them that S0 also served by robotaxi: ride 1,105 s in S0,
  849 s in S1.

### S1 by clock hour of request

| Hour | Requests | Robotaxi % | No free % | ETA > 10 min % | Wait s | Ride s | Same trip in H s | S1 all s | H all s | S1 − S0 s |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 4,753 | 100 | 0 | 0 | 124 | 509 | 519 | 632 | 519 | −15 |
| 1 | 2,784 | 100 | 0 | 0 | 152 | 518 | 526 | 669 | 525 | −13 |
| 2 | 2,563 | 100 | 0 | 0 | 153 | 523 | 531 | 675 | 530 | −16 |
| 3 | 3,989 | 100 | 0 | 0 | 178 | 513 | 521 | 691 | 521 | −15 |
| 4 | 10,290 | 100 | 0 | 0 | 163 | 517 | 528 | 679 | 527 | −18 |
| 5 | 28,412 | 88 | 1 | 11 | 246 | 527 | 535 | 746 | 538 | −19 |
| 6 | 56,946 | 41 | 27 | 32 | 324 | 566 | 567 | 713 | 575 | −15 |
| 7 | 78,966 | 27 | 41 | 31 | 336 | 637 | 643 | 748 | 648 | −23 |
| 8 | 76,390 | 28 | 38 | 34 | 332 | 627 | 632 | 747 | 641 | −31 |
| 9 | 72,266 | 31 | 36 | 33 | 326 | 602 | 620 | 724 | 626 | −29 |
| 10 | 73,781 | 30 | 37 | 32 | 328 | 603 | 617 | 720 | 620 | −23 |
| 11 | 80,482 | 27 | 41 | 31 | 332 | 627 | 636 | 734 | 639 | −28 |
| 12 | 86,384 | 24 | 40 | 36 | 334 | 669 | 668 | 769 | 666 | −23 |
| 13 | 88,996 | 23 | 42 | 34 | 335 | 657 | 655 | 760 | 657 | −24 |
| 14 | 98,346 | 20 | 43 | 36 | 340 | 696 | 700 | 793 | 702 | −24 |
| 15 | 111,218 | 16 | 41 | 42 | 351 | 795 | 793 | 892 | 794 | −30 |
| 16 | 106,785 | 16 | 28 | 55 | 348 | 793 | 831 | 918 | 840 | −65 |
| 17 | 91,055 | 22 | 43 | 35 | 337 | 663 | 691 | 775 | 693 | −37 |
| 18 | 72,639 | 31 | 35 | 33 | 324 | 575 | 589 | 697 | 595 | −22 |
| 19 | 56,225 | 42 | 24 | 33 | 318 | 546 | 554 | 691 | 558 | −12 |
| 20 | 41,319 | 60 | 11 | 29 | 305 | 523 | 529 | 712 | 533 | −10 |
| 21 | 28,522 | 94 | 0 | 6 | 155 | 510 | 518 | 656 | 518 | −32 |
| 22 | 18,680 | 100 | 0 | 0 | 105 | 506 | 514 | 611 | 513 | −14 |
| 23 | 11,337 | 100 | 0 | 0 | 110 | 505 | 513 | 615 | 513 | −14 |

How to read the table:
- From 6 a.m. to 8 p.m. the fleet is saturated: 24-43% of requests find no
  robotaxi free.
- At night every request is served, and the wait (105-180 s) is the whole
  robotaxi penalty.

### Parking sensitivity

Parking and walking are not modelled. Here a time P is added to every car
trip after the run. The scripted human's choice never depends on its own
drive time, so this changes no decision. Means and medians are of
door-to-door seconds; the data are in
`data/results/midpoint/full_day_parking_sensitivity.csv`.

| P (min) | H mean / median | S0 mean / median | S1 mean / median |
|---|---|---|---|
| 0 | 657 / 551 | 791 / 686 | 763 / 675 |
| 3 | 837 / 731 | 915 / 801 | 884 / 788 |
| 5 | 957 / 851 | 997 / 882 | 965 / 866 |
| 8 | 1137 / 1031 | 1121 / 1010 | 1086 / 990 |

- Break-even P, where the setup equals H: **7.2 min for S0** (430 s),
  **5.4 min for S1** (325 s).
- Published parking search times: about 2-3 min on average, from GPS
  traces in SF and Ann Arbor (Weinberger et al., read only via the SSTI
  summary). Shoup (2006) reviews 16 studies, which found 3.5-14 min of
  added trip time. No source for the walking time yet.

### Headroom for dispatch (S1, 7-9 a.m.)

- 97.3% of the 155,233 requests have a robotaxi drop-off within 500 m
  (straight line) in the 120 s after the request.
- That holds for 97.6% of the requests that were served and 97.1% of those
  that drove.
- The scripted dispatcher assigns only robotaxis that are already free.

## 8. Limitations to state with these results

| Limitation | Recorded in |
|---|---|
| One evaluation day (day 0), one seed: no spread yet; 10 days decided | [days-seeds-and-statistics.md](./days-seeds-and-statistics.md); [status](../../features/full-day-cpu-run/status.md) |
| Parking search and walking to the car not modelled (favours H and drivers) | [model-design.md](../simulation/model-design.md) |
| Time-of-day shape outside the CMP peaks borrowed from Ohio DOT arterial counts, not SF | [demand-fit.md](../scenario-and-data/demand-fit.md) 4 |
| Demand is 2015 (ConnectSF base year); occupancy is metro-area NHTS 2017; ride-hail occupancy from 73 trips | demand-fit.md 1, 7 |
| Only trips inside SF, cars only; no transit/walk/bike; every human owns a car | [model-design.md](../simulation/model-design.md) |
| Freeways excluded | [road-network.md](../simulation/road-network.md) 2 |
| Signal timing is synthetic (fixed 60 s, two phases, random offsets); real timing cards not requested | [signal-timing.md](../scenario-and-data/signal-timing.md) 1, 3 |
| Tunnel effect includes portal signal priority (on only in S1) | signal-timing.md 4 |
| Four of six depots hypothetical; ramps are placeholders (150 m, 25 mph) | [depots.md](../scenario-and-data/depots.md); [tunnel-layout.md](../scenario-and-data/tunnel-layout.md) |
| Locked rings released after 60 s (32-57 vehicles moved per day) | [queue-simulator.md](../simulation/queue-simulator.md) 8 |
| Scripted policies, not learned: human patience fixed at 10 min; dispatch by straight-line distance | [scripted-human-policy.md](../learning-methods/scripted-human-policy.md); [scripted-routing-and-trips.md](../learning-methods/scripted-routing-and-trips.md) |
| Peak memory of the full-day run not measured (feature acceptance gap) | [status](../../features/full-day-cpu-run/status.md) |
| Five decided routes R1-R5 not yet reported; all-trip means only | [metrics.md](./metrics.md) |
