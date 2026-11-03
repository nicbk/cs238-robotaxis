# Rewards

Nothing here is built yet.

## Stated by the author (2026-11-03)

1. **Human:** minimise their own travel time.
2. **Robotaxi:** a combination of:
   - minimising passenger wait plus ride time;
   - maximising the number of requests served;
   - maximising profit.
3. ~~Profit per state: passengers being serviced (from acceptance to
   drop-off) minus robotaxis on the road.~~ Superseded by item 4, because
   it rewarded slow service.
4. **Profit** (2026-11-03): a fare paid once per completed trip, scaled by
   the trip's straight-line distance, minus robotaxi time on the road. The
   fare part of the reward is therefore sparse.
5. **Total passenger travel time replaces passenger wait time**
   (2026-11-03): the robotaxi minimises passenger total travel time.
6. **Weights 40–40–20** (2026-11-03): passenger travel time 40%, profit
   40%, requests served 20%. Each component must be scaled appropriately
   so that the weights mean what they say.
7. **Per-robotaxi reward** (2026-11-03): each robotaxi has its own reward,
   not a shared fleet reward. The conflict resolver is trained on the sum
   of the competing robotaxis' rewards.
8. **Scaling** (agent's proposal, accepted by the author 2026-11-03):
   each component is put in comparable units before weighting. Passenger
   travel time is divided by the trip's free-flow travel time, and the fare
   and the time-on-road cost are expressed in one shared unit.
9. **Uniform exchange rate** (2026-11-03) inside the profit term, between
   the fare and the time-on-road cost.
10. **Unserved requests are charged** (2026-11-03): a robotaxi is charged
    for requests it leaves unserved, as part of its time-on-road cost.

## Agent's interpretations (proposals, awaiting the author's confirmation)

- **"Time on the road" means time not idling in a depot.** A robotaxi
  travelling to a depot counts; one parked in a depot does not. The cost is
  charged every step, per robotaxi on the road.
- **The fare is paid at drop-off,** with the straight-line distance taken
  from the passenger's origin to their destination.
- **"Total travel time"** runs from the passenger's request to their
  arrival at the destination, and counts for the robotaxi that served
  them.
- **Requests served** is counted per completed trip, so its scale is a
  count of trips.
- **What "uniform" means across units.** The fare is in straight-line
  distance and the cost is in time. Proposal: express the fare as time, the
  straight-line distance divided by a fixed reference speed. Then one unit
  of fare offsets one unit of robotaxi time on the road.
- **How unserved requests are charged.** Proposal: at every step, each free
  robotaxi on the road is charged for the open, unaccepted requests during
  that step, added to its time-on-road cost.

## Open questions (nobody has decided)

- **Depot robotaxis and the unserved-request charge.** If the charge is
  part of time *on the road*, a robotaxi idling in a depot escapes it. At
  peak demand, a depot would then be a place to hide from open requests.
  Should free robotaxis in depots also be charged?
- **Which requests count for which robotaxi.** All open requests citywide
  for every free robotaxi (matching what it observes), or only those near
  it? Charging every robotaxi for every open request makes this term act
  much like a shared fleet reward.
- **Overlap between terms.** "Requests served" and the per-trip fare both
  reward completed trips. Are both needed?
- **Cancellations.** Does the robotaxi objective penalise a passenger who
  cancels and drives instead, beyond the lost service?
