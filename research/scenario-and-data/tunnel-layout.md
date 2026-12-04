# Tunnel layout

Where the robotaxi-only tunnels run, how a tunnel is represented in the
queue model, and where vehicles enter and leave it. Status: **decided by the author
(2026-11-04)**, except the ramp details listed under open questions.

Already decided elsewhere, and binding here:
- tunnels are robotaxi-only ([../simulation/model-design.md](../simulation/model-design.md), item 7);
- the robotaxi policy decides tunnel use as a turn at a junction (same
  document, item 10);
- every training phase uses the same tunnel layout, and the comparison
  without tunnels runs the same schedule on a network without them
  ([../learning-methods/training-schedule.md](../learning-methods/training-schedule.md));
- the road graph is clipped to the San Francisco city boundary
  ([../simulation/road-network.md](../simulation/road-network.md)).

## Stated by the author

- The proposal (2026-10, PDF in [../../high-level-research/](../../high-level-research/DESIGN.md))
  says the tunnels and their entry and exit points are added by hand
  "along high traffic corridors", using Boring Company tunnels as the
  model of the technology.

## Decided by the author (2026-11-04)

1. **Start with one corridor, Geary Blvd / 19th Ave** ("yes, let's start
   with geary/19th corridor"), inside the city limits. Proposal 1 below.
   Not built yet.
2. **Tunnel speed 35 mph, and vehicles 1–2 seconds apart as seen in
   testing,** "to assume the ideal configuration". This replaces the
   6-second safety-analysis headway of proposal 3. Not built yet.
3. **The six portal locations of proposal 5 are accepted** ("seem
   reasonable to me"): downtown Geary near Market/Kearny, Geary at Van
   Ness, Geary at Masonic, Geary at Park Presidio, 19th Ave at Noriega,
   and 19th Ave at Holloway. They are still to be snapped to graph
   junctions. Not built yet.
4. **Minimum headway 1.0 s** (agent's interpretation of decision 2,
   confirmed by the author: "one second works"): 3,600 vehicles per hour per
   tunnel lane. At 35 mph (15.6 m/s), 1 s is a front-to-front spacing of
   about 15.6 m, or about 11 m of gap behind a 4.7 m Model Y. The headway
   is a scenario parameter, so 2.0 s (1,800 per hour) can be run as a
   separate sensitivity experiment. Not built yet.
5. **Twin one-way tunnels, one lane in each direction** (proposal 2
   confirmed). Not built yet.
6. **Tunnels are ordinary robotaxi-only road segments with no traffic
   lights** (proposal 3 confirmed). Not built yet.
7. **Ramps are modelled as a turn at a junction** (proposal 4 confirmed).
   Not built yet.
8. **The downtown portion runs straight under Geary** (proposal 6
   confirmed). Not built yet.

## Possible follow-up experiment, after the milestone (author, 2026-11-04)

**Not built, and not part of the milestone.** The milestone uses the
corridor as decided above. Recorded so it is not lost:

- **The concern** (author): "having a segment where either end must enter
  or exit can cause traffic problems". On a line with ends, every robotaxi
  still in the tunnel at an end must leave there, so the end portals can
  become chokepoints.
- **The idea** (author): "the ideal robotaxi subway would be a full loop
  with entrance points along the loop that can enter to/exit from the loop
  from the sides (at incoming/outgoing angles)", with "another path from
  holloway ave all the way back around to geary street so that a robotaxi
  theoretically never needs to slow down". Entry and exit are then side
  ramps that merge into and split from moving tunnel traffic, like freeway
  on- and off-ramps, rather than ends that every vehicle must pass through.
- **When to run it** (author): "if we observe that the tunnels end up
  getting congested like surface level streets due to the entrance/exit
  chokepoints".
- **Still to decide when it is taken up:** the return path from Holloway
  Ave back to Geary; how a merge from a side ramp is modelled in the queue
  model; and the measurement that triggers it. *Agent's proposal for that
  measurement:* the tunnel counts as congested if, in the busiest hour,
  the average speed on tunnel segments falls well below 35 mph, or queues
  on the exit ramps and the end portals back up into the tunnel. The
  thresholds are not chosen.
- As an experiment it changes one thing, the tunnel layout, against the
  milestone's corridor as the baseline (AGENTS.md, "Change one thing per
  comparison").

## Loop experiment, built (author, 2026-12-04)

The follow-up above is taken up for the final report: "add another tunnel
experiment with the same setup and scheduling optimization as with the
partial tunnel segment, but here with the whole tunnel loop completed".

1. **Return route** (author: "we can do the ocean ave + mission st
   direction"): from 19th Ave at Holloway east under Ocean Ave, then north
   under Mission St, back to Geary at Kearny.
2. **Portal density like the corridor's** (author: "make sure similar
   entrance density as there is in the existing segment"). Agent's choice
   of places: Mission at 16th St, Mission at 24th St, Mission at Ocean,
   Ocean at Geneva. Measured on the built network: corridor 12.7 km, 5 gaps
   of 1.60-3.67 km (mean 2.54); return leg 11.3 km, 5 gaps of 1.42-3.47 km
   (mean 2.26). The loop is 24.0 km per direction with 10 portals.
3. **Side ramps everywhere:** every portal has an entry and an exit ramp in
   each direction, so no portal is an end. Merging is the existing rule
   (tunnel traffic first, ramp vehicles take the remaining capacity). The
   return leg is modelled like the corridor: tunnel segments are straight
   lines between portals.
4. **Same everything else:** setup `L` is S1's network with the loop;
   compared with S1 (scripted) and E1 (learned dispatch) on the same window.

Code: `network/tunnels.py` (`loop=True`), `network/config.py`
(`RETURN_PORTALS`, `LOOP_PORTALS`, `tunnel_loop`), setup `L` in
`experiments/full_day.py`. Results:
[../learning-methods/dispatch-experiment-a.md](../learning-methods/dispatch-experiment-a.md).

## Evidence

### A sourced San Francisco corridor: Geary Blvd / 19th Ave

- The SFCTA adopted the *Geary/19th Ave Subway and Regional Connections
  Study* in June 2026
  ([final report, 2026-06-23](https://www.sfcta.org/sites/default/files/2026-06/SFCTA_Geary-19th_Subway_and_Regional_Connections_Study_Final_Report_2026-06-23.pdf);
  [Resolution 26-64](https://www.sfcta.org/sites/default/files/2026-07/R26-64%20Geary-19th%20Ave%20Subway%20and%20Regional%20Connections%20Study.pdf)).
  It came out of the ConnectSF Transit Strategy (2021).
- Corridor (report, section 1): from downtown near the Salesforce Transit
  Center, west under Geary Blvd through the Western Addition, as far as
  the Inner Richmond; south under Golden Gate Park; then under 19th Ave
  through the Sunset, Ingleside and Parkmerced; ending near Daly City BART.
  The turn south is somewhere between Masonic and Park Presidio
  (section 3.1.4).
- Size: about 10 miles, dual track, about 5–6 stations. The modelling
  assumed 16–19 minutes from Daly City to downtown, including stops
  (section 4.1). Station spacing "in line with" BART in the city: about
  0.5 mile on Mission, about 1 mile further south. **Station locations are
  not chosen**; they are left to later phases of the SFCTA study.
- Two downtown variants: straight east under Geary towards Market Street,
  or a turn via Civic Center towards the Salesforce Transit Center
  (Figures 3-1 and 3-2).

### It is a high-traffic corridor by measured counts

SFCTA CMP 2025, Table A3-1, average weekday vehicles at the 14 counted
intersections
([report](https://www.sfcta.org/sites/default/files/2025-12/SFCTA_CMP_Report_2025_FINAL_2025-12-16.pdf)):

| Intersection | AM peak (7–9) | PM peak (4:30–6:30) |
|---|---|---|
| Park Presidio Blvd and Geary Blvd | 9,896 | 10,839 |
| 19th Ave and Holloway Ave | 8,216 | 8,421 |
| Portola Dr and O'Shaughnessy/Woodside | 6,512 | 7,695 |
| South Van Ness Ave and 13th St | 6,915 | 7,286 |
| 3rd St and 16th St | 7,056 | 2,815 |
| (9 other locations) | 966–4,439 | 1,304–5,127 |

The two busiest counted intersections are both on the Geary/19th corridor.
Only 14 intersections are counted, so this supports the corridor but does
not rank all corridors.

### How Boring Company tunnels operate (the technology the proposal names)

- **LVCC Loop, Las Vegas.** One lane per tunnel; operating speed 35 mph
  ([Wikipedia, Vegas Loop](https://en.wikipedia.org/wiki/Vegas_Loop); taken
  from a search summary, not the article itself). Early LVCVA records
  ([TechCrunch, 2021-11-12](https://techcrunch.com/2021/11/12/early-data-from-elon-musks-las-vegas-loop-shows-a-slower-yet-popular-service/)):
  - the end-to-end trip averaged nearly 4 minutes, against a 2-minute
    target;
  - the safety analysis assumes a **6-second headway** between cars; in a
    70-car test, cars entered and left stations 1–2 seconds apart;
  - peak observed throughput was 1,355 passengers per hour (by mid-July
    2021), at about 2 passengers per car, against a 4,400 per hour goal.
- **Music City Loop, Nashville** (under construction): described as twin
  one-way tunnels from downtown to the airport, running under state-owned
  roads, for Tesla robotaxis only
  ([NewsChannel 5](https://www.newschannel5.com/news/music-city-loop-map-reveals-proposed-tunnel-route-from-nashville-airport-to-state-capitol-amid-transit-plan-concerns);
  [WSMV, 2026-02-25](https://www.wsmv.com/2026/02/25/tn-governor-approves-lease-permit-underground-tesla-tunnel-project-connecting-downtown-nashville-bna/);
  from search summaries). Its reported length varies between sources
  (9.5 to 19 miles).

A 6-second headway is 600 vehicles per hour per lane. A surface lane is
often taken as roughly 1,800–1,900 vehicles per hour at saturation (a
common traffic-engineering figure, not yet checked against a primary
source here). On the 6-second assumption, one tunnel lane carries about a
third of one surface lane.

## Agent's proposals (all accepted 2026-11-04, see decisions above)

1. *(Accepted as decision 1.)* **One corridor: Geary Blvd / 19th Ave**, inside the city limits (from
   downtown to the county line near 19th Ave and Junipero Serra Blvd),
   about 9 miles. Reasons: it is the city's own adopted subway corridor;
   its two intersections are the busiest that the CMP counts; and one
   corridor keeps the comparison with and without tunnels about one
   change. More corridors can be added later as separate experiments.
2. **Twin one-way tunnels**, one lane each, as in both Loop systems.
3. **Represented as ordinary queue segments** in the same graph, flagged
   robotaxi-only, with:
   - speed limit 35 mph (LVCC operating speed);
   - ~~capacity from a minimum headway, 6 s (600 vehicles per hour), the
     LVCC safety-analysis figure.~~ Superseded by decision 2 (1–2 s).
   No signals in the tunnel.
4. **Entry and exit points are portals**: a ramp segment in each
   direction between a surface junction and a tunnel node. A robotaxi
   enters by choosing the ramp as its turn at that surface junction. At a
   tunnel node, it chooses to continue or to take the exit ramp. This uses
   the junction-turn action already decided, with no new action type.
5. *(Locations accepted as decision 3.)* **5–6 portals**, matching the SFCTA's 5–6 stations, about 1–2 miles
   apart. Candidate locations, to be snapped to graph junctions once the
   network is rebuilt: downtown (Geary near Market/Kearny), Geary at Van
   Ness, Geary at Masonic, Geary at Park Presidio (the turn south),
   19th Ave at Noriega, and 19th Ave at Holloway (SF State). These are the
   agent's choice; the SFCTA has not chosen station locations.
6. **Downtown end straight under Geary**, the SFCTA's simpler variant,
   not the Civic Center one.

## Open questions (nobody has decided)

- Whether to add corridors later, for example Van Ness Ave (US-101) or a
  north–south route east of Twin Peaks (separate experiments).
- Whether the tunnel crosses Golden Gate Park between Geary and 19th Ave,
  as the SFCTA corridor does (no surface road-for-road equivalent is
  needed, because the tunnel is its own segments).
- The ramp length and speed.
- Whether a portal is also a surface signal phase (a ramp joining a
  signalled intersection) or a free merge.
- The surface saturation flow used for comparison: 1,800 vehicles per
  hour per lane is proposed in [signal-timing.md](./signal-timing.md),
  from the FHWA Traffic Signal Timing Manual.
