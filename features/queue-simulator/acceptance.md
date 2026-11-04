# Queue simulator: acceptance criteria

Checked by running the feature the way it will be used (AGENTS.md,
"Verify against intent, by running it").

- Conservation: vehicles in = vehicles out + vehicles on the network, at
  every step.
- Free flow: on an empty network a trip takes the sum of length / speed
  limit plus signal waits.
- Capacity: no segment discharges faster than its capacity or holds more
  than its storage.
- Signals: a red movement discharges nothing; the priority phase at a
  portal junction gets 10 s more green.
- One-way: no vehicle traverses a segment against its direction.
- Reference: on a small network with the same demand, link flows and
  travel times agree with UXsim within a tolerance stated in advance.
- Same seed on CPU gives a bit-identical run.
