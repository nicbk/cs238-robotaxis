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
8. **The human policy learns** (2026-11-03): whether to accept a robotaxi
   given its quoted pickup time; when to give up waiting for an accepted
   robotaxi; and, when driving, which turn to take at each junction. A
   separate human policy matters because humans cannot use tunnels, and
   sharing a policy with robotaxis would distort the robotaxi policy.
9. **Only some humans have a private vehicle.** A human without one cannot
   fall back to driving. The author's figure is 61% of trips with a
   fallback (from the proposal's LendingTree statistic). See the open
   question below on the source of this figure.
10. **The robotaxi policy is optimised jointly** (2026-11-03) over request
    matching, turns at junctions (including tunnel use), and moving
    robotaxis to and from depots. The goal is high overall performance,
    not isolating the effect of each decision type.
11. **Policy observations** are recorded in
    [../agent-interface/index.md](../agent-interface/index.md). The detailed
    discussion is still to come.

## Agent's interpretations (proposals, awaiting the author's confirmation)

- **Queues per turning movement.** Each segment holds one queue per exit
  movement (left, straight, right), not a single queue. A single queue
  distorts signal effects when an approach has several lanes with
  separately signalled turns
  ([queue-model signal control paper](https://www.academia.edu/15190590/Simulation_of_Urban_Traffic_Control_A_Queue_Model_Approach)).
  Per-movement queues also fit items 3 and 8, because a turn choice then
  decides which queue the vehicle joins.
- **Traffic lights gate queue outflow on fixed timing plans.** They are not
  learned, so the comparison varies one thing at a time. MATSim's signals
  extension models lights the same way: groups of lights showing the same
  colour, controlled per intersection
  ([MATSim signals API](https://matsim.org/apidocs/signals/12.0/org/matsim/contrib/signals/package-summary.html)).
- Superseded by item 8: "in time" was read as a fixed random patience per
  human. Accepting and giving up are now learned decisions. Fixed-patience
  models from the ride-hailing literature
  ([mean-field ride-hailing paper](https://arxiv.org/pdf/2504.02346);
  [reneging bandit paper](https://arxiv.org/pdf/2111.12431)) remain
  candidates for a scripted human baseline.
- **A spawned private vehicle appears at the human's origin.** Parking and
  walking to the car are not modelled.

## Open questions (nobody has decided)

- **Source of the private-vehicle share.** The proposal's LendingTree poll
  says 39% of Americans find car ownership a financial stretch. That
  measures affordability, not whether they have a car. The direct measure
  is the share of SF households with no vehicle (ACS table B08201 for SF
  County). The latest figure found so far is 30.7%, from ACS 2008–2012
  data cited by an SFMTA fact sheet. That figure is outdated, and it comes
  from a search summary because the document could not be opened from this
  session. A household share is also not a trip share, and commuters from
  outside SF probably have cars more often.
- **What each policy is rewarded for.** Humans presumably minimise their
  own travel time. The robotaxi objective is not yet stated (passenger
  wait and ride time, requests served, fleet cost?). Two learning
  populations with different rewards form a general-sum game.
- **Training schedule.** The proposal trains humans first without tunnels,
  then freezes them and trains robotaxis. Human accept and give-up
  decisions only exist once robotaxis exist, so humans must be trained
  with robotaxis present. Train both at once, alternate, or something
  else?
- **Do agents know the road map?** See
  [../agent-interface/index.md](../agent-interface/index.md).
- Fleet size, depot locations, tunnel layout,
  signal timings, and the demand data are all still to be chosen.
