# Scripted policies: acceptance criteria

Checked by running the feature the way it will be used (AGENTS.md,
"Verify against intent, by running it").

- On an uncongested network, every passenger is picked up and delivered.
- A* routes equal networkx shortest paths on the same weights.
- A human whose robotaxi ETA exceeds 10 minutes drives instead.
- Robotaxis start the day in depots, split by first-period demand, and
  return to the nearest depot after a drop-off.
