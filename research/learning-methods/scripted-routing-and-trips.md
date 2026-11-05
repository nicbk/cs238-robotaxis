# Scripted routing and the trip lifecycle, as built

How the scripted robotaxi and human policies
([scripted-robotaxi-policy.md](./scripted-robotaxi-policy.md),
[scripted-human-policy.md](./scripted-human-policy.md)) are run at city
scale. Built in feature
[scripted-policies](../../features/scripted-policies/status.md).

## Decided by the author (2026-11-05: "yes" to the agent's proposal)

1. **Fastest routes from next-turn tables.** Every refresh period, the
   travel time from every junction to every junction is computed on the
   current segment travel-time estimates (Dijkstra, in SciPy's compiled
   code). A vehicle at a junction takes the legal movement that minimizes
   (estimated time on the next segment + time from its end to the
   destination). This gives the exact fastest route on those weights, the
   same answer as the decided A* search; only the algorithm differs.
   Measured 2026-11-04: 11 s for all destinations on one CPU.
2. **Refresh every 5 simulated minutes.**
3. **Current speeds** are a moving average of the travel times vehicles
   actually take on each segment (free-flow time where nobody has passed
   recently).
4. **Trip ends:** a trip starts and ends at the surface junction nearest
   its sampled point; a robotaxi picks its passenger up at the origin
   junction (the boarding radius being open).

## Agent's interpretations (awaiting the author)

- **Two tables,** one on surface segments only (private cars) and one
  including tunnels and ramps (robotaxis), both refreshed together. The
  refresh runs in 4 worker processes, each computing a share of the
  destinations from the same graph; nothing is shared between them but
  their inputs and results.
- **Travel-time estimate per segment** (seconds): when vehicles leave a
  segment in a step, the estimate moves towards their mean time on it with
  a 300 s time constant. A segment with queued vehicles and no departures
  is at least as slow as its oldest queued vehicle has been on it. An empty
  segment relaxes back towards its free-flow time with the same time
  constant. Kept in the simulator, so a learned policy can read the same
  estimates.
- **Assignment order:** each step, unassigned waiting humans are served in
  request order (longest waiting first). Each takes the nearest free
  robotaxi on the road, by straight line from the junction it is heading
  to, unless the nearest depot with an idle robotaxi is closer, in which
  case a robotaxi leaves that depot. A robotaxi taken by one request is no
  longer free for the next in the same step. This also answers the open
  question in scripted-robotaxi-policy.md: the longest-waiting human is
  served first.
- **ETA** quoted to a human: the robotaxi's remaining time on its current
  segment plus the table time from that segment's end to the pickup
  junction. A robotaxi leaving a depot starts from the depot junction.
- **Robotaxi states:** idle in a depot (off the road); heading to a pickup
  (committed); carrying a passenger; heading back to the nearest depot
  (free: can be assigned on the way). Reaching its depot junction, an empty
  robotaxi leaves the road and idles there.
- **Depot split at the start of the day:** 5,700 robotaxis divided among
  the six depots in proportion to the early-morning origin mixture's mass
  nearest each depot (100,000 points sampled with the scenario seed),
  rounded by largest remainder.
- **Private cars** enter the road on the best outgoing segment from the
  origin junction, at the moment the human decides to drive, and leave it
  at the destination junction.
- **A trip whose origin and destination junction are the same** takes no
  time and is recorded as such (no vehicle is used).

## Open questions (nobody has decided)

- The 300 s time constant of the travel-time estimate.
- Whether a 5-minute refresh is affordable for training; it is measured in
  feature full-day-cpu-run.
