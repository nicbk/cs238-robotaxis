# Depots

How many depots there are, where they are, and what they hold. Status:
**number, option and start-of-day split decided by the author (2026-11-04);
exact sites and capacity still open.**

## Decided by the author (2026-11-04)

1. **Six depots, option B** ("We can go with plan B for six total
   depots"): the two real sites (201 Toland St, Bayview; 14th St, Mission)
   plus four hypothetical sites spread over the city. Not built yet.
2. **The fleet starts the day split across the depots** ("Yes we can start
   with fleet split across depots"), in proportion to the first period's
   demand nearest each depot (proposal 3). Not built yet.

## Agent's interpretation of decision 1 (confirmed by the author, 2026-11-04)

- The four hypothetical depots are in the neighbourhoods given as examples
  in option B: the Richmond, the Sunset, the Marina, and near the
  Excelsior. The exact junctions are the agent's choice, to be made when
  the network is rebuilt, and listed here for review. Snapped in the
  network build (2026-11-04), shown on its map, and accepted by the author
  ("yes"): Toland St (201 Toland St, 82 m to the nearest junction), 14th St
  at Folsom St, Balboa St at 25th Ave, Taraval St at 30th Ave, Lombard St at
  Fillmore St, and Mission St at Geneva Ave.

Binding context: all robotaxis start the day in depots; a robotaxi can
travel to the nearest depot and idle there while still accepting
passengers; the scripted policy returns to the nearest depot after a
drop-off ([../simulation/model-design.md](../simulation/model-design.md),
item 14;
[../learning-methods/scripted-robotaxi-policy.md](../learning-methods/scripted-robotaxi-policy.md)).
Idling in a depot does not count as time on the road
([../learning-methods/rewards.md](../learning-methods/rewards.md)).

## Evidence

- **Waymo's main SF depot is at 201 Toland St, Bayview**, in an industrial
  area between a freeway overpass and warehouses. It has 19 charging
  stations, each charging two vehicles
  ([Understanding AI](https://www.understandingai.org/p/waymos-investments-in-san-francisco)).
  Business Insider is reported to call it Waymo's largest SF facility,
  able to service hundreds of robotaxis (from a search summary).
- **A second facility on 14th Street in the Mission**, for maintenance and
  charging, from a photo caption
  ([SF Standard, 2023-10-06](https://sfstandard.com/2023/10/06/san-francisco-waymo-robotaxi-maintenance-parking-lot/);
  from a search summary, exact address not found).
- Depots meet local opposition: the Board of Supervisors rejected
  expanding the Toland site, and residents complained of honking at night
  at a depot near housing
  ([Understanding AI](https://www.understandingai.org/p/waymos-investments-in-san-francisco);
  search summaries). Real depots therefore sit on industrial land, which
  in SF is mostly in the east and southeast.

## Agent's proposals (2 and 3 accepted as decisions 1 and 2)

1. **Unlimited capacity, no charging.** A depot is a junction where any
   number of robotaxis can idle. Charging is not modelled, consistent with
   the model design, which has no battery state.
2. **Locations, two options:**
   - **A. Real sites only:** Toland St (Bayview) and 14th St (Mission).
     Realistic, but both are in the east, so the west side and the tunnel
     corridor are 5–10 km from any depot, and the morning start is slow
     there.
   - **B. Real sites plus spread depots (recommended):** the two real sites
     plus about four more, chosen so that every part of the city is within
     a few kilometres of a depot: for example in the Richmond, the Sunset,
     the Marina, and near the Excelsior. These are hypothetical sites; real
     depots there would need land that may not exist.
3. **Start of day:** the fleet is split between depots in proportion to
   the early-morning (first period) demand nearest each depot.

## Open questions (nobody has decided)

- **Proposal 1, unlimited capacity and no charging**, was not answered.
  The agent will build it this way unless the author objects.
- The exact sites (to be snapped to graph junctions once the network is
  rebuilt).
- Whether depot capacity matters (for example, a cap of a few hundred
  robotaxis, as at Toland St).
