# Vehicle load estimate for San Francisco

The author asked (2026-11-03): with a San Francisco population of about
900k, roughly how many vehicles are on the road at once, and therefore how
many would a per-vehicle simulation have to run at the same time?

Status: **estimate by the agent, order of magnitude only.** The sources
are search-result summaries: sfmta.com and sfcta.org could not be fetched
from this session (network policy), so figures were not read from the
original documents. Inputs marked *assumption* have no source and are
awaiting review.

## Method

Little's law: the number of vehicles on the road at peak equals the number
of vehicle trips that start in the peak hour times the average time a
vehicle spends driving within the city.

    peak vehicles = daily vehicle trips × peak-hour share × trip duration

## Inputs

| Input | Range used | Basis |
|---|---|---|
| Daily vehicle trips touching SF | 1.5M – 2.7M (central 2.0M) | SFMTA mode-share surveys, from SF-CHAMP totals: 2.15M private-auto person trips/day (fall 2019), 2.73M including carpool and ride-hail (fall 2021), out of ~4.4M total trips. These include trips by non-residents ([SFMTA](https://sfmta.com/media/31192/download)). Person trips are converted to vehicle trips with an occupancy of 1.0–1.4 (*assumption*). |
| Peak-hour share of daily trips | 7% – 12% (central 9%) | Traffic-engineering K factor. Urban facilities are at the low end of a 7–12% band ([K factor overview](https://en.wikipedia.org/wiki/K_factor_(traffic_engineering)); [Caltrans definitions](https://dot.ca.gov/-/media/dot-media/programs/traffic-operations/documents/census/peak-hour/f0017710-peak-hour-definitions-k-and-d-factors.pdf)). This is a per-road measure, applied here to the whole city (*assumption*). |
| Time driving within SF per trip | 15 – 30 min (central 20 min) | TomTom: about 20.5 min to drive 10 km in SF at rush hour ([SF Examiner](https://www.sfexaminer.com/news/transit/san-francisco-rush-hour-traffic-was-among-us-worst-in-2023/article_534dcc2e-afec-11ee-a172-3779fa574951.html)). The range is an *assumption*. |

The 900k population is close to the population the SF-CHAMP totals were
computed for, so rescaling to 900k changes the result by much less than
the ranges above. The size of the gap was not looked up.

## Result

| Case | Vehicles on the road at peak | Vehicle-hours per day |
|---|---|---|
| Low | ~26,000 | ~375,000 |
| Central | ~60,000 | ~670,000 |
| High | ~160,000 | ~1,350,000 |

The high case multiplies every pessimistic input together, so it is a
loose upper bound.

**Cross-check against an independent figure.** SFCTA's "TNCs Today" (late
2016 data) estimated more than 5,700 ride-hail vehicles on SF streets at
the weekday peak, making 15% of intra-SF vehicle trips
([SFCTA TNCs Today](https://www.sfcta.org/projects/tncs-today)). If that
15% also holds for vehicles on the road, the total is about 5,700 / 0.15 ≈
38,000. This counts intra-SF trips only. It agrees with the central case to
within a factor of two.

**Answer: roughly 30,000–80,000 vehicles at once at peak, with ~60,000 as
the working figure.** A per-vehicle simulation of the full city would need
to run tens of thousands of vehicles simultaneously.

## What that implies for a per-vehicle simulation

Cost scales with vehicle-updates (vehicles × time steps). The central case
gives about 670,000 vehicle-hours per simulated day:

- at the proposal's 0.25 s step: ~9.6 × 10⁹ vehicle-updates per simulated
  day;
- at a 1 s step (SUMO's default, *unverified*): ~2.4 × 10⁹.

SUMO is commonly quoted at up to 100,000 vehicle-updates per second on one
core of a 1 GHz CPU. The METS-R authors extrapolate this to 300,000–400,000
on a modern CPU. Both numbers are secondary and unverified, and throughput
depends on vehicle density
([METS-R performance notes](https://umnilab.github.io/METS-R_doc/performance.html);
[TU Berlin text on computing speed](https://svn.vsp.tu-berlin.de/repos/public-svn/publications/kn-old/book/html/node66.html)).
Taking 100k–400k updates per second:

| Step | Wall-clock time per simulated day (central case) |
|---|---|
| 0.25 s | ~7 – 27 h |
| 1 s | ~2 – 7 h |

This covers SUMO's built-in driver models only. Handing each vehicle to an
external Python controller through TraCI slows it sharply. A 2014 SUMO
presentation measured 1× real time with individual TraCI calls, against 50×
with none ([Blokpoel 2014](https://eclipse.dev/sumo/documents/2014/Presentation_Interface%20between%20proprietary%20controllers%20and%20SUMO_RobbinBlokpoel.pdf)).
The proposal's target of at least one simulated minute per real second (60×)
works out, at the central peak and a 0.25 s step, to about 14 million
vehicle-updates per second. That is 36–144 times the single-core figures
above, before any policy inference or ray-casting.

**Implication (agent's reading, for discussion):** training a learned
policy needs many simulated episodes. A per-vehicle simulation of all of
San Francisco for a full day is therefore out of reach for this project's
timeline and budget. A per-vehicle approach would have to shrink the problem:
a corridor or district instead of the city, a time window instead of 24 h,
a sampled population, or learned control only for robotaxis, with humans
on built-in driver models. Each of these is a separate option for the
simulator decision in [index.md](./index.md).
