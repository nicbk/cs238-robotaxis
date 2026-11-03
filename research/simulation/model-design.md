# Simulation model design

Canonical statement of what the simulated world models: roads, signals,
tunnels, depots, vehicles, and the trip lifecycle. Each entry says who
decided it and when. Nothing here is built yet.

Related canonical statements:
- [demand-model.md](./demand-model.md): how humans and their trips are
  generated.
- [../agent-interface/index.md](../agent-interface/index.md): what each
  policy observes and does.
- [../learning-methods/index.md](../learning-methods/index.md): rewards,
  the scripted robotaxi policy, MCTS, and the training schedule.

## Stated by the author (2026-11-03)

1. **Traffic model: road-segment queues** ("inclined to"; see
   [index.md](./index.md) for the own-simulator decision).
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
9. ~~Only some humans have a private vehicle (61% of trips).~~
   Superseded by item 12.
10. **The robotaxi policy is optimised jointly** (2026-11-03) over request
    matching, turns at junctions (including tunnel use), and moving
    robotaxis to and from depots. The goal is high overall performance,
    not isolating the effect of each decision type.
11. **Policy observations and actions** are recorded in
    [../agent-interface/index.md](../agent-interface/index.md).
12. **Every human owns a car** (2026-11-03), so every human can fall back
    to driving by spawning their private vehicle. This is chosen for
    modelling simplicity, and can be changed later. If a share is
    reintroduced, the author's starting figure would be 69.3% with a car,
    which is 100% minus the 30.7% of SF households with no vehicle.
13. **Trip lifecycle** (2026-11-03):
    1. A human is spawned at an origin with a destination (see
       [demand-model.md](./demand-model.md)) and requests a robotaxi.
    2. The human may cancel the request while no robotaxi has accepted
       them yet (2026-11-03). The human may accept or deny the robotaxi
       based on its initial pickup time estimate (ETA), on the same time
       step that the robotaxi accepts. Whether the human can still cancel
       after accepting is in conflict between two statements; see the
       open questions. A human who denies or cancels spawns their private
       vehicle and drives (item 6).
    3. A robotaxi that accepts a passenger is committed to picking them up.
       It has no action for reneging on an acceptance.
    4. The human automatically boards once the robotaxi is within a very
       short radius of them.
    5. The human cannot leave the robotaxi while riding. They
       automatically leave it when it reaches their destination.
14. **Depots** (2026-11-03): all robotaxis start the simulated day in
    depots ("storage facilities"). A robotaxi can commit to travelling to
    the nearest depot and idling there. It can still accept passengers
    while travelling there or idling.
15. **A robotaxi with no passenger keeps driving** (2026-11-03): it
    continues down its current road and takes turns at junctions, and can
    choose to return to a depot.
16. **Vehicles move along a segment automatically** (2026-11-03): every
    vehicle continues along its current road segment (queue) at the
    segment's speed limit. Policies act only at junctions and for the
    non-driving decisions.
17. **Agents know the static road map** (2026-11-03): the junction each
    turn leads to comes from the road map, which is realistic because
    static city maps are common. Live traffic is not known everywhere (see
    [../agent-interface/robotaxi-policy.md](../agent-interface/robotaxi-policy.md)).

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
- **One passenger per robotaxi** (no ride pooling): a robotaxi accepts a
  passenger only when it is not carrying or committed to one.
- **A cancelled reservation releases the robotaxi.** A human cancelling
  frees the committed robotaxi to accept another passenger. The
  no-reneging rule (item 13.3) binds the robotaxi, not the human.
- Superseded by item 8: "in time" was read as a fixed random patience per
  human. Accepting and giving up are now learned decisions. Fixed-patience
  models from the ride-hailing literature
  ([mean-field ride-hailing paper](https://arxiv.org/pdf/2504.02346);
  [reneging bandit paper](https://arxiv.org/pdf/2111.12431)) remain
  candidates for a scripted human baseline.
- **A spawned private vehicle appears at the human's origin.** Parking and
  walking to the car are not modelled.

## Open questions (nobody has decided)

- **Can a human cancel after accepting a robotaxi?** Earlier
  (2026-11-03) the author stated that the human can cancel a reservation
  at any point before boarding, so the policy can react to an ETA that
  stalls because of congestion. Later the same day the author stated that
  cancelling happens while no robotaxi has accepted the human, and that
  "that is the time period when the human is able to cancel". Read
  literally, the later statement removes cancelling after acceptance, and
  with it the stalled-ETA reaction. Which is intended?
- **The 30.7% no-vehicle figure** (behind item 12's 69.3%) is from ACS
  2008–2012 data, cited by an SFMTA fact sheet that could not be opened
  from this session. It is a share of households, not of trips. It only
  matters if a car-ownership share is reintroduced.
- Fleet size, the number and locations of depots, the tunnel layout and its
  entry and exit points, signal timings, and the boarding radius are all
  still to be chosen.
