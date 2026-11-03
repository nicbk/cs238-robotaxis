# Simulation model design

Canonical statement of what the simulation models. Each entry says who
decided it and when. Nothing here is built yet.

## Stated by the author (2026-11-03)

1. **Traffic model: road-segment queues** ("inclined to", not yet final).
   Each road segment is a queue with a capacity and a travel time, not a
   per-vehicle driving simulation. Evidence:
   [vehicle-load-estimate.md](./vehicle-load-estimate.md).
2. **Two policies:** one for robotaxis, one for humans.
3. **Robotaxi routing:** robotaxis on the road are queued along routes, and
   the robotaxi policy decides which turn to take at each junction.
4. **Robotaxi depots** store robotaxis during low-demand hours (e.g. early
   morning).
5. **Traffic lights** on surface streets, so surface traffic is not free
   flowing.
6. **Human behaviour:** a human prefers to request a robotaxi, but takes it
   only if the assigned robotaxi reaches them in time. Otherwise a private
   vehicle is spawned onto the road for that human.
7. **Tunnels are robotaxi-only.** Private vehicles can only use surface
   streets.

## Agent's interpretations (proposals, awaiting the author's confirmation)

- **Queues per turning movement.** Each segment holds one queue per exit
  movement (left, straight, right), not a single queue. A single queue
  distorts signal effects when an approach has several lanes with
  separately signalled turns
  ([queue-model signal control paper](https://www.academia.edu/15190590/Simulation_of_Urban_Traffic_Control_A_Queue_Model_Approach)).
  Per-movement queues also fit item 3, because the turn choice then decides
  which queue a robotaxi joins.
- **Traffic lights gate queue outflow on fixed timing plans.** They are not
  learned, so the comparison varies one thing at a time. MATSim's signals
  extension models lights the same way: groups of lights showing the same
  colour, controlled per intersection
  ([MATSim signals API](https://matsim.org/apidocs/signals/12.0/org/matsim/contrib/signals/package-summary.html)).
- **"In time" is a random patience per human.** Each human has a maximum
  willing wait. The ride-hailing literature commonly models this as a
  random maximum wait or an exponential abandonment clock
  ([mean-field ride-hailing paper](https://arxiv.org/pdf/2504.02346);
  [reneging bandit paper](https://arxiv.org/pdf/2111.12431)).
- **A spawned private vehicle appears at the human's origin.** Parking and
  walking to the car are not modelled.

## Open questions (nobody has decided)

- Does the human decide **up front** from a quoted pickup time, or **wait
  and then give up** when patience runs out (leaving the robotaxi with a
  wasted trip)?
- What does the **human policy learn**, beyond the request-then-fallback
  rule? Candidates: the driving route on surface streets (adapting to
  congestion), or nothing (a fixed behavioural model).
- Which robotaxi decisions are **learned and which are heuristic**:
  matching requests to robotaxis, turns at junctions (routing, including
  tunnel use), and moving robotaxis to and from depots or high-demand areas?
- Does every human have a private vehicle to fall back on?
- The patience distribution, fleet size, depot locations, tunnel layout,
  signal timings, and the demand data are all still to be chosen.
