# Demand model

Canonical statement of how humans, and the trips they want to make, are
generated over the simulated day. Nothing here is built yet.

## Stated by the author (2026-11-03)

1. **Demand is fixed, not learned.** It follows a predefined, realistic
   distribution, and it drives both the human and the robotaxi policies
   throughout the day.
2. **Time periods.** The day is divided into discrete periods with
   different demand patterns, for example early-morning low demand, the
   morning rush hour, noon tourist patterns, and the afternoon return rush
   hour.
3. **Spatial distribution per period.** Each period has a mixture of
   Gaussians over the map, giving the expected number of humans who wish to
   travel from each point. It is a continuous distribution over the map
   that can be sampled from.
4. ~~**Spawning** by one point and one Bernoulli per step.~~ Superseded by
   item 6, because it allowed at most one spawn per step. As originally
   stated: simulation time steps are much finer than the spacing
   between periods. (The author wrote that "timesteps run much slower than
   the time spacing of each different prior distribution". This is read as
   meaning steps are much *shorter* than a period; see interpretations.)
   1. Sample a point from the period's distribution, with its associated
      expected number of requests.
   2. Use that number as the parameter of a Poisson distribution, and
      compute the Poisson CDF up to the actual time-step frequency.
   3. Sample a Bernoulli with success probability equal to that CDF value.
      On success, spawn a human at that point.
   (The author confirmed that "CDF" meant the cumulative distribution
   function.)
5. ~~**Destination** sampled from the same distribution as the
   origin.~~ Superseded by item 7, because it made flows symmetric.
6. **Spawning** (2026-11-03): two distributions. First a Poisson for the
   number of humans requesting travel across the map in a time step. Then
   that sampled number of origins is drawn from the period's origin
   mixture.
7. **Separate origin and destination mixtures** (2026-11-03) for each
   period.
8. **Scope: intra-SF car trips only** (2026-11-04), drive plus Uber/Lyft,
   about 1.73M person trips on a typical (Tuesday–Thursday) weekday.
   Transit, walking and cycling are not modelled. Source and fit:
   [../scenario-and-data/demand-fit.md](../scenario-and-data/demand-fit.md).
   Not built yet.
9. **Destinations depend on the origin's district** (2026-11-04). The
   destination mixture's weights depend on the district the origin is in,
   fitted to the SF model's district-to-district matrix
   ([../scenario-and-data/demand-fit.md](../scenario-and-data/demand-fit.md),
   proposal 6). Not built yet.
10. **Demand is interpolated between periods** (2026-11-04), so the load
    does not jump at period boundaries ("so that we dont have jagged
    instantaneous changes to load which would be unrealistic"). The
    mechanism is a proposal, in
    [../scenario-and-data/demand-fit.md](../scenario-and-data/demand-fit.md).
    Not built yet.
11. **Time-of-day shape** (2026-11-04): the AM peak (7–9 a.m.) holds 12.1%
    and the PM peak (4:30–6:30 p.m.) 13.4% of the day's trips, from CMP
    all-vehicle counts on SF streets; the remaining 74.5% follows the 2017
    NHTS Bay Area weekday car-trip start times
    ([../scenario-and-data/demand-fit.md](../scenario-and-data/demand-fit.md),
    decision 4). Built 2026-11-04; the rest of the day's shape replaced
    2026-11-05 (item 13).
12. **One request is one party in one car, not one person** (author,
    2026-11-05: "vehicles were mapped 1:1 to people; doesn't that
    inherently mean there are too many cars", then "Address each of the
    problem you brought up"). The 1.73M person trips become about 1.30M
    vehicle trips: drive person trips divided by 1.337 people per car and
    Uber/Lyft person trips by 1.276 people per ride, both measured in the
    2017 NHTS (agent's choice of measure, awaiting review; details in
    [../scenario-and-data/demand-fit.md](../scenario-and-data/demand-fit.md),
    decision 7). Implemented in `demand/build.py` (`trips_per_day`).
13. **The rest of the day follows measured counts, not trip start times**
    (author, 2026-11-05, same words). The shape outside the two CMP windows
    is Ohio DOT's weekday hourly car counts on urban principal arterials
    (2021), not the NHTS (agent's choice of source, awaiting review;
    [../scenario-and-data/demand-fit.md](../scenario-and-data/demand-fit.md),
    decision 4). Implemented in `demand/time_profile.py`.

## Agent's interpretations (proposals, awaiting the author's confirmation)

- **"Time steps much finer than periods."** The demand distribution is
  constant within a period, and a period spans many simulation steps.
- **The Poisson mean is the period's total rate times the step length:**
  `N ~ Poisson(Λ·Δt)`, where Λ is the expected number of requests per unit
  time across the whole map in that period. This is the standard way to
  sample a space-varying Poisson process.
- ~~**Each human's destination is drawn independently of their origin,**
  from the period's destination mixture.~~ Superseded by item 9: measured
  against the district matrix, independent draws misplace 28% of trips.

## Open questions (nobody has decided)

- ~~**Total daily demand.**~~ Answered by item 8 (1.73M per weekday).
- **Very short trips.** Independent draws from the same dense cluster
  produce many trips of a few hundred metres. Many of those would be walked
  in reality. Is a minimum trip length needed?
- ~~**Boundaries between periods.**~~ Answered by item 10 (interpolated).
- **Calibration source.** The mixture components, weights, and totals per
  period are not yet chosen, nor is the data they are fitted to (research
  category `scenario-and-data/`).
- ~~**Scope of demand.**~~ Answered by item 8 (car trips only).
