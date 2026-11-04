# Fleet size

How many robotaxis the scenario has. Status: **decided by the author
(2026-11-04).**

## Decided by the author (2026-11-04)

1. **Start with a fleet of 5,700 robotaxis** ("yes we can do 5700 fleet
   size to start with"). Proposal 1 below. Fleet size is a scenario
   parameter (proposal 2). Not built yet.

Binding context: every human owns a car and prefers a robotaxi, and drives
only if the robotaxi does not reach them in time
([../simulation/model-design.md](../simulation/model-design.md), items 6 and
12). Demand is about 2M vehicle trips a day, all simulated
([../simulation/demand-model.md](../simulation/demand-model.md);
[../simulation/vehicle-load-estimate.md](../simulation/vehicle-load-estimate.md)).
So the fleet size sets what share of trips robotaxis can serve at all.

## Evidence

- **Ride-hail scale (primary source, old).** SFCTA *TNCs Today*, data from
  November–December 2016: on an average weekday, "more than 5,700
  ride-hail vehicles operate on San Francisco streets during the peak
  period", making "more than 170,000 vehicle trips within San Francisco",
  "15 percent of all intra-San Francisco vehicle trips"
  ([SFCTA](https://www.sfcta.org/projects/tncs-today)). The peak hours are
  not given on that page.
- **Robotaxi scale today (secondary, uncertain).** Waymo has said "more
  than 800" vehicles in commercial operation across the Bay Area (2025,
  [SF Examiner](https://www.sfexaminer.com/news/transit/waymo-finally-admits-there-are-way-more-robotaxis-in-sf-now/article_9c1d1d93-276a-4644-858a-3c29bc25b407.html));
  later reports say more than 1,000 in the Bay Area (from search
  summaries). No official 2026 city-only count was found.

## What a fleet size can serve (estimate, agent)

Little's law: busy robotaxis = trips started per second × time each trip
holds a robotaxi. Inputs:
- peak hour = 9% of 2.0M trips = about 50 trips per second (central case of
  the vehicle-load estimate);
- each trip holds a robotaxi for 20–25 minutes: a 15–20 minute ride (the
  load estimate's in-city driving time) plus about 5 minutes to reach the
  pickup (*assumption*). Repositioning and depot trips are ignored, so these
  are lower bounds on the fleet needed.

| Fleet | Share of peak-hour trips it can serve, at most |
|---|---|
| 1,000 (robotaxi scale today) | about 1.3–1.7% |
| 5,700 (ride-hail scale, 2016) | about 8–10% |
| 10,000 | about 13–17% |
| 60,000–75,000 | all peak trips |

## Agent's proposals (proposal 1 accepted as decision 1)

1. **Fleet of 5,700 robotaxis**, the measured ride-hail fleet on SF streets
   at the weekday peak. It is sourced, it is a fleet size San Francisco has
   actually absorbed, and it serves a visible share of trips (up to about
   8–10% at peak). The tunnel's capacity of 3,600 vehicles per hour per
   direction (at a 1 s headway) is then not obviously the bottleneck.
2. **Fleet size is a scenario parameter.** A different fleet size is its
   own experiment, compared against the same baseline (AGENTS.md, "Change
   one thing per comparison").

## Open questions (nobody has decided)

- The 2016 figure counts vehicles on the street at the peak, not the
  total fleet. Whether a later experiment varies the fleet size.
- The 5-minute pickup time is an assumption.
- With every human preferring a robotaxi, demand far exceeds any realistic
  fleet, so most requests go unserved and those humans drive. This is the
  decided model; noted here because it shapes what the comparison
  measures.
- Cost: the robotaxi policy may attend to every other robotaxi's state,
  which scales as fleet² ([../agent-interface/robotaxi-policy.md](../agent-interface/robotaxi-policy.md)).
  At 5,700 that is about 3 × 10⁷ pairs per decision round.
