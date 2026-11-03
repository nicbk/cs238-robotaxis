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

## Open questions (nobody has decided)

- **The exchange rate** inside the profit term: how much fare per unit of
  straight-line distance, against how much cost per unit of robotaxi time
  on the road.
- **Travel time of passengers a robotaxi did not serve.** With per-robotaxi
  rewards, a robotaxi is only charged for its own passengers' travel time.
  Nothing charges it for a request it left unserved. The 20% requests-served
  term partly covers this.
- **Overlap between terms.** "Requests served" and the per-trip fare both
  reward completed trips. Are both needed?
- **Cancellations.** Does the robotaxi objective penalise a passenger who
  cancels and drives instead, beyond the lost service?
