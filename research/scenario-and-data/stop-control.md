# Stop signs at unsignalled intersections

How stop-controlled intersections are represented. Status: **decided by the author
(2026-11-04: "yes" to the proposals below).** The sign data are built into
the network (feature road-network-build); the departure rules are built in
the queue simulator (feature queue-simulator), not yet.

## Stated by the author (2026-11-04)

- "At intersections without signals, cars still need to stop at stop
  signs."

Until now, an unsignalled junction was implicitly free-flowing
([../simulation/model-design.md](../simulation/model-design.md) only
models signals). That would make surface traffic too fast.

## Evidence

- **SFMTA Stop Signs dataset**, DataSF
  [`4542-gpa3`](https://data.sf.gov/d/4542-gpa3), PDDL, downloaded
  2026-11-04 (SHA-256 `edbe7159...85fef32`). One row per stop sign, with
  the stopped street, the cross street, the direction of the traffic it
  stops (`st_facing`: NB, SB, EB, WB), and the intersection's city street
  id (`cnn`). Measured:

  | Signs at an intersection | 1 | 2 | 3 | 4 | 5+ |
  |---|---|---|---|---|---|
  | Intersections | 1,209 | 840 | 419 | 1,586 | 56 |

  11,179 signs at **4,110 intersections**, against 1,247 signalled
  intersections attached in the network build. Most four-sign
  intersections are all-way stops; one- and two-sign intersections are
  mostly two-way stops (a minor street stopping at a major one).
- **All-way stop capacity** (Highway Capacity Manual 7, via the NCHRP
  rural highway guide,
  [chapter 13](https://nap.nationalacademies.org/read/27895/chapter/13);
  search summary): base departure headways of 3.9 s with no vehicles on
  conflicting approaches, rising to 4.7, 5.8 and 7.0 s as more conflicting
  approaches are occupied (geometry group 1). A 2002 validation study puts
  the total capacity of a single-lane all-way stop at about 1,450–2,000
  vehicles per hour, depending on the model
  ([SWOV record](https://swov.nl/en/publicatie/total-capacities-all-way-stop-controlled-intersections-validation-and-comparison-highway);
  search summary).
- **Two-way stop capacity** (HCM, as printed in HCS software reports,
  [example](https://ftp.dot.state.oh.us/PUB/Districts/D08/Programmatics/2026-January/WAR-42%20(PID%20124588)/Safety%20Study%20Appendices/Appendix%20E%20-%20HCS%20Capacity%20Software%20Output.pdf);
  search summary): a minor-street vehicle needs a gap in major-street
  traffic. Base critical headways 7.1, 6.5 and 6.2 s and follow-up
  headways 3.5, 4.0 and 3.3 s for the minor movements (by the agent's
  reading: left, through, right). The HCM capacity formula itself has not
  been read from a primary source yet.

## Decided by the author (2026-11-04)

1. **Proposals 1–5 below are accepted.** Proposal 1 (attaching signs) is
   implemented in `src/cs238_robotaxis/network/stop_signs.py` and
   `control.py`. Measured on the built network: 10,155 of 11,174 located
   signs matched to an approach (377 have no direction, 452 had no approach
   within 30 m and 45 degrees); 69 signs at signalled junctions are ignored;
   **1,866 all-way and 2,243 two-way stop junctions**. Proposals 2–4 are to
   be built in the queue simulator.

2. **Proposal 2 corrected** (author, 2026-11-05, "yea"): each approach of
   an all-way stop discharges at its own headway, side by side, instead of
   one vehicle at a time for the whole junction. The HCM headways are per
   lane on each approach; served one at a time, a four-way stop passed at
   most 514 vehicles per hour, against the 1,450–2,000 cited above.
   Details: [../simulation/queue-simulator.md](../simulation/queue-simulator.md)
   (decision 6 and the gridlock diagnosis).

## Agent's proposals (accepted 2026-11-04)

1. **Attach stop signs in the network build**, as signals are: each sign
   is matched to the junction it stands at and to the incoming segment
   whose direction of travel matches `st_facing`. A junction where every
   incoming street approach has a sign is an **all-way stop**; one where
   only some do is a **two-way stop**, and the unstopped approaches are the
   major street. A signal takes precedence if both are present.
2. **All-way stop in the queue model** (superseded in part: see decision
   2 above): approaches with waiting vehicles
   are served one vehicle at a time, in turn. Each departure takes 3.9,
   4.7, 5.8 or 7.0 s when 1, 2, 3 or 4 approaches are occupied. This is a
   simplification of the HCM's cases, which depend on which approaches
   (opposing, left, right) are occupied, not only how many.
3. **Two-way stop in the queue model:** the major street flows as an
   unsignalled street. A minor approach discharges at the HCM gap-acceptance
   capacity for the current conflicting major-street flow, using the
   critical and follow-up headways above. Every minor-street vehicle stops,
   so even with no major traffic it leaves at most one per follow-up
   headway.
4. **Everyone stops the same way:** robotaxis and private cars obey stop
   signs alike. Ramps meeting an unsignalled portal junction are treated as
   a stopped (minor) approach.
5. **Built in two places:** the sign data in the network build (feature 2),
   the departure rules in the queue simulator (feature 3), with
   known-answer tests (for example, a lone vehicle at an all-way stop
   waits its 3.9 s; a minor approach with no major traffic discharges one
   vehicle per follow-up headway).

## Open questions (nobody has decided)

- The matching radius (30 m) and angle (45 degrees): the agent's choices.
- Rows with no `st_facing` (378) and the 16 rows with status `L`: what
  they mean, and whether they are used.
- Whether the free-flow check in [../testing-qa/index.md](../testing-qa/index.md)
  then includes stop delays (it should).
