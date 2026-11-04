# Depots

How many depots there are, where they are, and what they hold. Status:
**proposal by the agent (2026-11-04), awaiting the author.** Nothing here is
decided.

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

## Agent's proposals (awaiting the author's confirmation)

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

- Option A or B, and if B, the exact sites (to be snapped to graph
  junctions once the network is rebuilt).
- Whether depot capacity matters (for example, a cap of a few hundred
  robotaxis, as at Toland St).
- How the fleet is split between depots at the start of the day.
