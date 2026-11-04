# Metrics

What is measured in an evaluation day. Status: **decided by the author
(2026-11-04)**, except the items under open questions.

## Decided by the author (2026-11-04)

1. **The routes are accepted** ("the routes make sense"): R1–R5 and all
   trips, as in proposal 3. Not built yet.
2. **All five routes are compared across experiments** ("we can compute
   the travel time statistics for the five routes you have mentioned and
   compare them across experiments"). This replaces the agent's split into
   two primary routes and descriptive others. Not built yet.
3. **The surface-only setups are checked against the real congestion
   reports** ("we should compare the resulting metrics (without the
   experimental subways added; surface street only) with the actual
   congestion reports to see if the baselines are realistic with regard to
   how congestion actually appears"). Not built yet.
4. **The caveat, in the author's words:** "we acknowledge that the
   behavior that we've optimized in the humans & robotaxis are artificial,
   but that they represent some notion of optimal transport given the real
   congestion patterns that we've introduced into the POMDP."

5. **Confirmed 2026-11-04** (author: "yes" to each): the interpretation of
   decision 3 and the Holm–Bonferroni marking below, and proposals 1, 2
   and 4–6 (one record per trip, door-to-door time, mean and 90th
   percentile per route and hour, the secondary metrics, and the 3 a.m. to
   3 a.m. day with at most 2 hours to finish). Not built yet.

## Agent's interpretations (confirmed by the author, decision 5)

- **Which setups decision 3 covers:** every setup without tunnels, that
  is H, S0 and L0 ([comparisons.md](./comparisons.md)), not only H. Each
  is checked the same way (proposal 7).
- **Several comparisons at once.** Comparing 6 routes (five plus all
  trips) for each question makes it likely that one shows a difference by
  chance. Proposal: report every route's interval, and also mark which
  differences survive a Holm–Bonferroni correction across the 6 routes of
  that question. Hour-by-hour results are shown as curves with intervals,
  without per-hour claims.

## Agent's proposals (all accepted 2026-11-04; 3 changed by decision 2)

1. **One record per trip.** Every human trip is logged: origin and
   destination (point and district), request time, how it was made
   (robotaxi, or own car after a denial or cancellation), pickup wait,
   in-vehicle time, arrival time, and whether it used a tunnel. Every
   metric below is computed from these records, which are stored with the
   run (see [../experiment-tracking/index.md](../experiment-tracking/index.md)).
2. **Primary metric: door-to-door travel time**, from the request to
   arrival at the destination, whatever the mode. It includes waiting for
   a robotaxi and any time lost before a cancellation. Measuring ride time
   alone would make robotaxis look faster than they are.
3. **Routes are district pairs** of the SF model's 12 districts (the same
   districts the demand is fitted to; polygons from the
   [SFCTA API](https://api.sfcta.org/api/csf_dist15)). Checked with the
   polygons: the Financial District (Montgomery and California) is in
   *Downtown*, the Inner Richmond (Clement and 6th Ave) in *Richmond*, and
   SF State (19th Ave and Holloway) in *Sunset*. Geary and Masonic is in
   *Western Market*.

   | Route | Window | Why |
   |---|---|---|
   | R1 Richmond → Downtown | arrivals 8:30–9:30 a.m. | The proposal's first example ("inbound Financial District ... arrivals at 9 AM"), from the corridor's west end |
   | R2 Downtown → Richmond | whole day, and by hour | The proposal's second example |
   | R3 Sunset ↔ Downtown | by hour | The corridor's full length |
   | R4 Richmond ↔ Sunset | by hour | The busiest district pair for car trips (23,178 a day each way, [demand-fit](../scenario-and-data/demand-fit.md)) |
   | R5 Mission/Potrero ↔ Bayshore | by hour | Control: busy, but away from the corridor |
   | All trips | by hour | Citywide effect |

   ~~R1 and R2 are the **primary** results, fixed before any run; the rest
   are reported as descriptive.~~ Replaced by decision 2: all routes are
   compared.
4. **Per route and hour: mean and 90th percentile** of door-to-door time.
   Humans minimise their own travel time, so the mean is the natural
   summary; the 90th percentile shows the worst ordinary trips.
5. **Secondary metrics:** share of requests served by robotaxi; pickup
   wait; cancellations; vehicle-hours and vehicle-km on the road; empty
   robotaxi km; and per tunnel segment, vehicles per hour and mean speed
   (this is also the trigger for the loop follow-up in
   [../scenario-and-data/tunnel-layout.md](../scenario-and-data/tunnel-layout.md)).
6. **End of day:** the day runs from 3:00 a.m. (the start of the SF
   model's early-morning period) to 3:00 a.m. the next day. Trips
   requested before the end are followed until they arrive, for at most 2
   more hours; any still unfinished are counted and reported, never
   dropped silently.
7. **Check the simulator against measured SF speeds before any
   comparison** (accepted as decision 3, for all surface-only setups). With
   humans only (no robotaxis), simulated AM-peak and
   PM-peak speeds on the CMP segments are compared with the CMP 2025
   measurements per segment
   ([AM](https://www.sfcta.org/sites/default/files/2025-12/SFCTA_CMP2025_AttA1-1_CMP_Segments_Average_Speeds_AM_Peak.csv),
   [PM](https://www.sfcta.org/sites/default/files/2025-12/SFCTA_CMP2025_AttA1-2_CMP_Segments_Average_Speeds_PM_Peak.csv)).
   The 2025 network averages are 16.1 mph (AM) and 14.7 mph (PM) on
   arterials. This is the project's reference check (AGENTS.md, "Compare
   against the reference"). The files hold per-segment speeds for every
   CMP year from 1991 to 2025 (checked 2026-11-04). **The 2015 speeds are
   the better reference**, because the trip matrix is for 2015; 2025 is
   reported beside it. The 2015 network averages are still to be read
   from the files.

## Open questions (nobody has decided)

- The tolerance for the speed check, and what happens if it fails
  (recalibrate saturation flow or demand, or proceed and report it).
