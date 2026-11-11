# Queue simulator design

Canonical statement of how the queue simulator moves vehicles. It builds on
[model-design.md](./model-design.md) (road-segment queues, per-movement
queues, policies acting at junctions),
[../scenario-and-data/signal-timing.md](../scenario-and-data/signal-timing.md)
and [../scenario-and-data/stop-control.md](../scenario-and-data/stop-control.md).
Built in feature [queue-simulator](../../features/queue-simulator/status.md).

## Decided by the author (2026-11-04: "yes" to the agent's recommendations)

1. **Travel, then queue, with storage.** A vehicle entering a segment
   travels its length at the speed limit, then joins the queue of its turn
   at the far end. A segment holds at most its storage: 7.5 m of segment per
   vehicle per lane. A full segment admits no one, so queues spill back
   upstream across junctions.
2. **Turn queues share the lanes.** Each segment has one queue per exit
   movement. The segment's discharge capacity is shared among its movements
   in proportion to how many vehicles each has waiting.
3. **U-turns only at dead ends.** A U-turn movement is allowed only where
   it is the junction's only exit. *Refined by the agent (2026-11-05, awaiting the
   author):* read as "only where there is no other way on", that is, when
   every movement of the segment is a U-turn. The literal "only exit" left
   four segments in the city with no legal movement at all: hairpins and
   two-segment loops at the ends of cul-de-sacs (Fisher Loop, Portola Drive,
   27th Street, Presidio Terrace), whose two exits both turn back sharply.
4. **Tunnel merges:** where an entry ramp joins a tunnel, vehicles already
   in the tunnel go first; ramp vehicles take what capacity is left, within
   the tunnel's 1 s headway (3,600 vehicles per hour).
5. **1-second time step.**
6. **All-way stops: each approach discharges at its own headway**
   (author, 2026-11-05, in two steps from the gridlock diagnosis below).
   First: an approach whose first vehicle cannot move (its next segment is
   full) must not hold up the others ("we do the all way stops fix").
   Then: HCM departure headways are per lane on each approach, so each
   approach releases its first vehicle once its own headway (3.9, 4.7, 5.8
   or 7.0 s for 1, 2, 3 or 4+ occupied approaches) has passed, side by
   side with the others ("yea", replacing "one vehicle at a time" in
   accepted proposal 2 of
   [../scenario-and-data/stop-control.md](../scenario-and-data/stop-control.md)).
   A four-way stop with every approach busy passes about 2,000 vehicles per
   hour. Implemented in `simulation/simulator.py` (`_all_way_choice`),
   tested in `tests/simulation/test_known_answers.py`.
7. **Divided intersections become one junction** (author, 2026-11-05,
   option A of the gridlock diagnosis). The network build merges junctions
   that are close together with OSMnx `consolidate_intersections`, so the
   short inner segments of a divided intersection disappear. Implementation
   and the merge distance: [road-network.md](./road-network.md).
8. **Locked rings are released** (author, 2026-11-06: "Yes fix these
   three", after the S1 gridlock diagnosis; the mechanism and threshold are
   the agent's proposal, awaiting review). A stuck-time rule was rejected
   (2026-11-05) because moving stuck vehicles on regardless skews trip
   times. Instead, only a true ring qualifies: segments that are all full,
   each with its first vehicle waiting for the next segment of the ring, and
   no departure from any of them for 60 s (one signal cycle). Each such
   segment then passes its first vehicle to the next segment of the ring,
   ignoring room, so the ring turns by one place; vehicles still drive each
   segment for its full travel time, and none is removed or teleported.
   Long queues that end at a moving bottleneck are never touched. Basis:
   MATSim and SUMO remove or move stuck vehicles after a set time; SUMO
   alternatively lets a vehicle ignore a blocked junction after waiting,
   and advises a wait no shorter than the longest signal cycle; Saprykin,
   Chokani and Abhari (2020) compare three resolution strategies for
   spatial queue models (full text not read); Çolak et al. (2015) define
   gridlock as every link of a cycle being full (sources register).
   Implemented in `simulation/rings.py` (`ring_release`) and the discharge
   step of `simulation/simulator.py`; tested in
   `tests/simulation/test_known_answers.py` (a block loop locks for good
   without it and clears with it; a plain queue never triggers it). The
   full-day summary counts released vehicles (`ring_releases`).

## Agent's interpretations (awaiting the author)

How the decisions above and the decided signal and stop rules are turned
into a mechanism. Each is a choice the code makes.

- **When a policy decides.** A vehicle chooses its exit movement when it
  reaches the end of its segment (its free travel time has elapsed), then
  joins that movement's queue. It can instead choose to leave the network
  there (arrival at its destination). An illegal choice (a movement from
  another segment, a robotaxi-only segment for a private car, or a U-turn
  that is not at a dead end) raises an error instead of being corrected
  silently.
- **Discharge rates.** Surface segments: 1,800 vehicles per hour per lane
  (0.5 per second per lane). Tunnel segments and ramps: one vehicle per
  headway (1 per second). A movement's rate accumulates as a fractional
  credit each step while it has vehicles waiting; whole credits are spent on
  departures, and the credit resets when the queue empties, so capacity is
  never banked.
- **Signals.** Each signal's incoming approaches are split into two phases
  by direction: the approaches within 45 degrees of the axis of its widest
  approach form phase A, the rest phase B. Phase durations sum to the 60 s
  cycle and split in proportion to each phase's widest approach (lanes),
  clipped so each lies in 24–36 s. The last 4 s of each phase is lost time
  (yellow, all-red, start-up), so effective green is duration minus 4 s
  (20–32 s; the decided 22–36 s range was read as the displayed green).
  At a portal junction, the corridor phase gets 10 s more and the cross
  phase 10 s less, the cross phase keeping at least 20 s. A phase with no
  approaches (for example a pedestrian-only phase at a mid-block signal) is
  red for every vehicle. Offsets are uniform in [0, 60) s per signal, drawn
  from the scenario seed's own `signal_offsets` generator. Left turns are
  permitted in their phase with no reduction for opposing traffic.
- **All-way stops** (decision 6). "Occupied" counts the junction's
  approaches with any waiting vehicle. The headway counts from a
  departure; an approach that has been empty releases its first arrival at
  once. The HCM's finer cases (which of the opposing, left and right
  approaches are occupied) are not modelled, only how many are.
- **Two-way stops.** Major approaches discharge as uncontrolled. A minor
  approach's movement discharges at the gap-acceptance capacity
  c = v·e^(−v·t_c/3600) / (1 − e^(−v·t_f/3600)) vehicles per hour, where
  v is the junction's major-street discharge rate (an exponential moving
  average with a 60 s time constant) and (t_c, t_f) is (7.1, 3.5) s for a
  left turn, (6.5, 4.0) s straight and (6.2, 3.3) s right. With no major
  traffic, c = 3,600 / t_f. All major traffic counts as conflicting.
- **Who goes first into a full segment.** When the movements feeding a
  segment want more than its free storage and entry capacity, tunnel
  through traffic goes first (decision 4), then the others in an order that
  rotates by one movement each step, so no movement is always last. The
  order is stated, not left to array layout (AGENTS.md, "An order you did
  not choose").
- **New vehicles** enter at the start of a given segment through an entry
  buffer outside the network: they wait there, first come first served,
  until the segment has room. Vehicles that leave are removed at once.
- **Ties** in arrival order within one step are broken by vehicle index.

## Built and measured (2026-11-04)

Implemented in `src/cs238_robotaxis/simulation/`; checks in
`tests/simulation/` and `tests/city/`, results in the feature status.

- **Agreement with UXsim 1.15.1** on the same roads (10 m/s, 7.5 m jam
  spacing, 1,800 per hour per lane; UXsim's reaction time set to 1.25 s,
  which gives that capacity):

  | Scenario | UXsim | This simulator |
  |---|---|---|
  | 900 per hour on a one-lane road | 150.0 s, 150 trips | 152.0 s, 150 trips |
  | 2,700 per hour into a 2-to-1-lane bottleneck | 300.8 s, 450 trips | 302.4 s, 450 trips |

- **Speed on the full city, 4 CPUs:** about 6 ms per step with 3,600
  vehicles on the network, and 10-20 ms per step with 30,000-145,000. A
  simulated day is roughly 15-20 minutes at the expected loads; to be
  measured properly in feature full-day-cpu-run.
- **Gridlock under overload.** With 50 new cars per second each taking 60
  random turns (about 145,000 cars on the network after an hour), almost
  every car ends up queued and few leave: spillback loops lock the grid.
  At 15 new cars per second (20 random turns each) traffic stays steady
  (about 3,600 on the network). This is a known property of queue models
  with storage; MATSim handles it with a "stuck time" after which a car at
  the head of a queue is moved on regardless of room downstream.

## Open questions (nobody has decided)

- The 60 s moving-average time constant for two-way stops, and the 45 degree
  phase-assignment threshold.
- The tolerance for the agreement with UXsim (also open in
  [../testing-qa/index.md](../testing-qa/index.md)); 10% is used in the test
  (agent's choice).
- **Whether a stuck-time rule is needed.** To be decided with the author if
  realistic demand gridlocks in the full-day run.
  - **Observed 2026-11-05 at realistic demand** (setup S1, evaluation day 0,
    the 6-10 a.m. video from `experiments/video.py`, code 8a1d6fe): private
    cars on the road rose to 11,172 at 6:50, 89,250 at 8:30 and 165,641 at
    10:00, still rising after the morning peak, with almost every street
    red. A rough expectation is about 30,000 at once (about 105,000 trips
    per peak hour at 15-20 minutes each). Trips are not finishing: the grid
    locks up. The surface network holds 461,803 vehicles in all. The cause
    (spillback loops, a particular junction control, routing) is not yet
    diagnosed.
  - The full-day H run was stopped at simulated 5:45 a.m. (not yet at the
    point where gridlock appeared in the video); nothing from it is stored.
  - **Author, 2026-11-05: diagnose first.** A stuck-time rule is not wanted
    as the fix, because moving stuck vehicles on regardless of room skews
    the door-to-door time metric.
  - **Diagnosis, 2026-11-05** (`evidence/gridlock_probe.py H 9.5`, setup H,
    evaluation day 0, 3:00-9:30 a.m., code 685881a; outputs in
    `data/diagnostics/gridlock/H_9.5/`). At 9:30, 140,259 vehicles were
    queued and 4,717 travelling; 182,170 of 345,155 trips had finished.
    Two causes, both present from early in the morning:
    1. **Divided-intersection boxes lock.** Where two divided roads cross,
       the intersection is several junctions joined by very short segments
       (1,269 such segments in 521 signals, median storage 1 vehicle; 430 of
       them form a closed loop). These inner segments are not signalled
       (signal_plans.py: not stopped a second time), so vehicles enter
       whenever there is room, and the loop fills: each inner segment waits
       on the next and none can move. The first permanent locks appeared by
       5:00 a.m. with only about 1,500 vehicles travelling citywide, and the
       longest-stuck vehicles at 9:30 (16,300 s) were all in such loops of
       four 9-14 m segments holding 2-3 vehicles each. At 9:30, 65 of the
       163 rings of full segments contained an inner segment; segments in
       rings had median storage 3, against 13 for all surface segments.
    2. **All-way stops starve.** At 9:30, 24,749 vehicles waited at all-way
       stops whose next segment had room, median 2,681 s. Cause, from the
       code: an all-way stop serves the approach served longest ago; when
       that approach's first vehicle cannot move (its next segment is
       full), nothing departs, the approach stays "served longest ago", and
       it is chosen again every step, so the other approaches never go.
       1,038 of the 1,262 all-way junctions with such waiting vehicles also
       had a blocked approach.
    The blocking then spreads along full streets (112,178 vehicles waiting
    behind a full segment at 9:30), including large rings around downtown
    blocks. Whether rings remain once both causes are fixed is to be
    measured. Routing does not appear to be the cause: the median vehicle
    on the road had driven 22-27 segments throughout the morning.
  - **After both fixes, 2026-11-05** (decisions 6 and 7; same probe, code
    76d7e38; outputs in `data/diagnostics/gridlock/H_9.5/`, the earlier run
    in `H_9.5_before_fixes/`). At 9:30: 73,396 queued (140,259 before) and
    11,682 travelling; 258,913 of 345,118 trips finished (182,170 before).
    No ring before 6:30 (rings from 5:00 before); at 9:30, 1,136 vehicles
    in rings, largest 7 segments, none of storage 2 or less. Vehicles at
    all-way stops with room ahead waited a median 129 s (2,681 s before).
    But the network still saturates at the peak: trips finished per half
    hour rise to 43,607 by 8:00 and then fall to 27,825 by 9:30 while
    requests are 37,863-64,585 per half hour, and queues keep growing
    (46,509 vehicles behind a full segment at 9:30).
  - **Likely next cause: all-way stop capacity.** HCM departure headways
    (3.9-7.0 s) are per lane on each approach ("for each of the lanes on
    each of the approaches", NCHRP 08-135 guidebook, HCM AWSC chapter), so
    a four-way stop with all four approaches busy passes about four
    vehicles per 7 s. Accepted proposal 2 in
    [../scenario-and-data/stop-control.md](../scenario-and-data/stop-control.md)
    serves one vehicle at a time for the whole junction: 514 vehicles per
    hour at most, against the 1,450-2,000 per hour total for a single-lane
    all-way stop cited in the same document. The author decided to change
    it the same day (decision 6).
  - **After per-approach all-way stops, 2026-11-05** (decision 6 in full;
    code b8fbf51; outputs in
    `data/diagnostics/gridlock/H_9.5_per_approach_all_way/`). The network
    now clears after the peak: queued vehicles peak at 25,391 at 8:30 and
    fall to 18,257 at 9:00 and 16,090 at 9:30, while trips finished per
    half hour (47,876 then 47,065) exceed requests (37,863 then 44,519).
    At 9:30: 315,704 of 345,118 trips finished (258,913 with the previous
    model); 5,088 vehicles behind a full segment (46,509).
  - **Remaining: five small rings that lock and stay locked** (18 segments,
    177 vehicles at 9:30), all ordinary streets of 40-140 m: two blocks
    with all-way stops at every corner (Vicksburg/Elizabeth/Sanchez/24th,
    stuck since about 8:40; Bryant/19th/York/18th), and three small
    triangles or loops (Martin Luther King Jr Dr at Kezar Dr, stuck since
    about 7:57; Long Bridge St at Mission Bay Blvd; Bridgeview Way and
    Paseo). Each segment's queue waits on the next, full one. This is the
    queue model's known way of locking (spillback round a block), which
    real drivers avoid by not entering a junction they cannot clear. Not
    decided whether to address it, or how; vehicles inside never finish.
  - **The speed gap was mostly too many cars** (2026-11-05). With 1.73M
    person trips as cars and the NHTS shape, simulated AM peak CMP speeds
    were 10.8 mph against 15.4 measured (full-day-cpu-run status). With
    one car per party (1.30M vehicle trips) and the measured count shape
    (demand-model.md items 12-13), `evidence/speed_by_hour.py H 10`
    (code 18b551a) gives, on 132-136 CMP segments against INRIX April-May
    2025 for the same hours: 16.1 against 18.0 mph at 3 a.m. (ratio 0.95),
    15.5 against 18.3 at 6 a.m. (0.87), 14.7 against 16.4 at 7 a.m.
    (0.90), 14.5 against 14.7 at 8 a.m. (0.98), 14.7 against 15.4 at
    9 a.m. (0.96).
  - **Remaining: about 5-10% too slow even at night.** At 3 a.m. 31% of
    the time on those segments is waiting at signals (free travel 67%,
    stop signs under 1%). Signal offsets are random (signal-timing
    decision), so a vehicle meets each light at a random point of its
    cycle; real SF arterials are often timed in progression. Not decided
    whether to change.
  - Also noticed: requests rose again from 9:00 to 9:30 (37,863 then
    44,519 per half hour) after the 8:30 peak. Explained: the NHTS shape
    outside the AM window was scaled up by 1.169 and inside it down
    (demand-fit.md); gone with the count shape.
  - MATSim's version of the rule: a vehicle stuck at the head of a queue
    longer than `stuckTime` is moved onto the next link regardless of room.
    The default is 10 s in the QSimConfigGroup source and 30 s in recent
    documentation (sources register). Not decided here.
