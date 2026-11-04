# Queue simulator: status

**Complete (2026-11-04).** Commit in the last log entry.

## Log

- 2026-11-04: planned with the author; design decided (author: "yes" to
  the five recommendations) and recorded in
  research/simulation/queue-simulator.md, with the implementation choices
  listed there as awaiting review.
- 2026-11-04: built `src/cs238_robotaxis/simulation/`. Known-answer tests
  pass (16):
  - free flow: three 100 m segments at 10 m/s take 30-33 s;
  - conservation: added = exited + on the network + waiting to enter, at
    every step;
  - capacity: 2.0 s between departures in a saturated one-lane queue (1,800
    per hour), and no segment ever over its storage;
  - signals: a red approach discharges nothing; the portal's corridor phase
    gets 40 s against 20 s (30/30 without priority);
  - all-way stop: two queued vehicles leave 4 s apart (3.9 s at 1 s steps);
  - two-way stop: 4.0 s between minor departures with no major traffic
    (follow-up headway), 7-10.5 s with 900 major vehicles per hour (gap
    acceptance predicts 8.8 s);
  - illegal moves (wrong segment, U-turn away from a dead end, private car
    onto a ramp) raise; the same seed gives an identical run and a
    different seed changes the signal offsets.
  - Two defects found by these tests and fixed: capacity credit left over
    from a green was spent during the red; and the first vehicle into an
    empty queue waited one saturation headway (about 2 s per junction) even
    on an empty network.
- 2026-11-04: agreement with UXsim 1.15.1 within 1.5% on mean travel time
  and exactly on completed trips, below capacity and at a bottleneck (test
  tolerance 10%). Full-city run: 10 simulated minutes at 15 new cars per
  second conserve vehicles and respect storage, in 3.5 s of wall clock per
  600 steps. Under heavy overload (50 per second, 60 random turns each) the
  grid locks; recorded as an open question in
  research/simulation/queue-simulator.md. 64 default-tier and 8 city-tier
  tests pass. All acceptance criteria are met.
