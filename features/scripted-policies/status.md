# Scripted policies: status

**In progress (2026-11-05).**

## Log

- 2026-11-04: planned with the author.
- 2026-11-05: routing design decided by the author ("yes"): next-turn tables
  refreshed every 5 simulated minutes (research/learning-methods/
  scripted-routing-and-trips.md). Built `src/cs238_robotaxis/policies/`
  (routing, trip ledger, scripted day) and a per-segment travel-time
  estimate in the simulator.
- Route rows are computed on demand for the destinations in use, from the
  refresh's snapshot: identical results, and the first city hour went from
  179 s to 43 s of wall clock.
- Three defects found on the full city and fixed:
  1. **Ramps read as heading due north** (their two ends are the same
     point), so the turn from an entry ramp into a southbound tunnel was a
     "U-turn" and forbidden; robotaxis with no legal move silently left the
     road with their passengers. Ramps now take their tunnel's heading
     (network/assemble.py; the duplicate fix in signal_plans.py removed),
     and a vehicle with no legal move now raises an error.
  2. **Four segments had no legal movement** (hairpins and two-segment loops
     at cul-de-sac ends, whose exits all turn back). U-turns are now legal
     where there is no other way on (queue-simulator.md, refined decision 3,
     awaiting the author).
  3. **Routes on the junction graph ignored turn rules**, so a robotaxi
     could circle forever towards a pickup reachable only by a forbidden
     turn. Routing now runs on the graph of legal turns (one node per
     segment); the tables are [destination junction, segment].
- Worker processes now start with "spawn" (forking a process with PyTorch
  threads can deadlock), one pool per run.
- Tests: 77 default-tier (including routes against networkx on the turn
  graph, every passenger delivered on an uncongested network, impatient
  humans driving, everyone driving without robotaxis, the depot split) and
  14 city-tier (including every segment having a legal way on, and the
  first city hour served by robotaxi with every trip finishing), all pass.
- Still to do: record the first city hour's numbers with the final code,
  and close the feature.
