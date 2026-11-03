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
4. **Spawning.** Simulation time steps are much finer than the spacing
   between periods. (The author wrote that "timesteps run much slower than
   the time spacing of each different prior distribution". This is read as
   meaning steps are much *shorter* than a period; see interpretations.)
   1. Sample a point from the period's distribution, with its associated
      expected number of requests.
   2. Use that number as the parameter of a Poisson distribution, and
      compute the Poisson CDF up to the actual time-step frequency.
   3. Sample a Bernoulli with success probability equal to that CDF value.
      On success, spawn a human at that point.
5. **Destination.** For simplicity, the destination is sampled the same way
   as the origin, from the same distribution. Trips between two areas that
   are both dense are therefore more likely.

## Agent's interpretations (proposals, awaiting the author's confirmation)

- **"Time steps much finer than periods."** The demand distribution is
  constant within a period, and a period spans many simulation steps.
- **The spawn probability is the probability of at least one arrival in
  one step.** For a Poisson process with rate λ (expected requests per unit
  time), the probability of at least one arrival in a step of length Δt is
  `1 − exp(−λ·Δt)`. That is the CDF of the exponential waiting time
  between arrivals, evaluated at Δt.
- **Possible equivalent formulation (for discussion).** Per step, draw the
  number of new humans `N ~ Poisson(Λ·Δt)`, where Λ is the period's total
  rate across the map. Then draw `N` origins from the mixture. This is the
  standard way to sample a space-varying Poisson process, and it allows
  several spawns in one step. See the review notes in the open questions.

## Open questions (nobody has decided)

- **Spawn throughput.** If each step samples one point and one Bernoulli,
  at most one human spawns per step. With the earlier estimate of about 2M
  vehicle trips per day (about 23 per second on average, more at peak,
  [vehicle-load-estimate.md](./vehicle-load-estimate.md)), a 0.25 s step
  can spawn at most 4 per second. The formulation above removes the limit.
- **Direction of flows.** Drawing origin and destination independently from
  the same distribution makes flows symmetric within a period. Trips from
  the Richmond to the Financial District are then exactly as likely as the
  reverse, even in the morning rush. The proposal's metrics, such as
  inbound Financial District travel times for 9 AM arrivals, depend on that
  asymmetry. Separate origin and destination mixtures per period would
  capture it and stay simple.
- **Very short trips.** Independent draws from the same dense cluster
  produce many trips of a few hundred metres. Many of those would be walked
  in reality. Is a minimum trip length needed?
- **Boundaries between periods.** Demand jumps abruptly between periods.
  Should mixture parameters be interpolated?
- **Calibration source.** The mixture components, weights, and totals per
  period are not yet chosen, nor is the data they are fitted to (research
  category `scenario-and-data/`).
- **Scope of demand.** Does the simulation model all trips, or only trips
  that would otherwise be made by car? Transit, walking, and cycling trips
  are not modelled.
