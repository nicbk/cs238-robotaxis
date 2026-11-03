# Agent interface

Decides what each policy observes and what it can do. The simulation model
these policies act in is in
[../simulation/model-design.md](../simulation/model-design.md).

Status: **preliminary.** The author has stated the observations below
(2026-11-03). A detailed discussion is still to come.

## Policies and decisions

| Policy | Decisions |
|---|---|
| Robotaxi | Match requests, choose the turn at each junction (including tunnel use), move to and from depots. |
| Human | Accept or decline a robotaxi given its quoted pickup time; give up waiting; when driving (only if the human has a private vehicle), choose the turn at each junction on surface streets. |

## Observations stated by the author (2026-11-03)

- **Robotaxi:** the shared state, or learned message vector, of other
  robotaxis, and human travel requests.
- **Human:** the quoted pickup time of the assigned robotaxi, tracked over
  time, so the policy can learn to react when that time stops improving
  because of congestion.
- **Nearby traffic (both, when driving):** average vehicle speed at points
  on a circle of fixed radius around the vehicle. Once a junction is inside
  that radius, the vehicle speeds on each road into that junction, which
  shows which option is least congested.
- **Route memory (both navigation policies):** the route explored so far,
  as the subgraph of the road network visited.
- **Distance to destination (both):** straight-line distance to the
  destination, like a GPS distance readout. The intent is that the policy
  has the same information at every step as a heuristic search such as A*.

## Open questions

- **Do agents know the road map?** A* searches the full graph, using the
  straight-line distance only to guide that search. With only the explored
  subgraph and the straight-line distance, an agent has less information
  than A*: it is navigating a city whose map it does not know. Real drivers
  and robotaxis do have GPS maps. If agents know the map, a much
  stronger per-turn feature becomes available: the free-flow shortest-path
  distance to the destination through each road out of the junction. The
  policy would then mainly learn how to deviate from that route because of
  congestion, which is likely far easier to learn than navigation from
  scratch.
- **How route memory is represented.** A growing subgraph does not fit a
  fixed-size observation. Options include a fixed-size set of recently
  visited junctions, a recurrent state, or a graph encoder. This is decided
  together with `learning-methods/`.
- **How much quoted-pickup-time history the human sees:** a fixed window of
  past values, or a recurrent state.
- **Sensing radius, number of sample points, and update rate.** These are
  not yet chosen.
