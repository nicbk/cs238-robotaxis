# Simulation

Decides which simulator the project uses, at which level of detail, and
how a Python learner connects to it.

Status: **decided (author, 2026-11-03): we write our own Python
simulator**, not MATSim. It implements the road-segment queue model,
confirmed by the author (2026-11-03). The model's components are stated in
[model-design.md](./model-design.md). Still open: how the simulator is
built (road network source, vectorisation, performance).

## The question

The proposal names MATSim and also describes vehicle-level agents. These
agents act every 0.25 s on steering rate, acceleration, turn signals and
doors, and observe ray-casts out to 200 m. MATSim's default traffic model
(QSim) does not simulate that level of detail. Each road segment (a "link")
is a queue with a flow capacity, a storage capacity and a free-flow travel
time. Vehicles are only processed when they enter or leave a link, and
positions within a link are not tracked
([arXiv 2008.04762](https://arxiv.org/pdf/2008.04762);
[TU Berlin working paper](https://svn.vsp.tu-berlin.de/repos/public-svn/publications/vspwp/2015/15-15/2016-02-25_mixedTrafficHoles_submitted_tgf.pdf)).
MATSim does have an extension (DVRP/DRT) for dispatching taxi and
on-demand fleets online
([Bischoff & Maciejewski](https://svn.vsp.tu-berlin.de/repos/public-svn/publications/vspwp/2016/16-04/ANT_submitted_Bischoff_Maciejewski.pdf);
[DRT API docs](https://matsim.org/apidocs/drt/12.0/)).

The options under discussion:

1. **Per-road-segment simulation with fleet-level decisions** (e.g.
   MATSim). Robotaxis choose requests, routes and tunnel use, and humans
   choose a mode.
2. **Per-vehicle simulation** (e.g. SUMO) with vehicle-level control.
3. **A two-level mix** of the two.

## Documents

- [model-design.md](./model-design.md): canonical statement of what the
  simulation models (policies, routing, depots, signals, human fallback),
  with open questions.
- [demand-model.md](./demand-model.md): how humans and their trips are
  generated over the day.
- [road-network.md](./road-network.md): the SF road graph (OpenStreetMap),
  signals and speed limits (SFMTA), with measured sizes and coverage.
- [simulator-engine.md](./simulator-engine.md): UXsim measured on the SF
  graph, the decision load, and the proposed batched design.
- [evidence/](./evidence/README.md): scripts that produced the
  measurements.
- [vehicle-load-estimate.md](./vehicle-load-estimate.md): how many
  vehicles are on San Francisco roads at once, and what that implies for
  the cost of simulating each vehicle individually.

- [queue-simulator.md](./queue-simulator.md): how the queue simulator moves
  vehicles (decided 2026-11-04; implementation choices awaiting review).
