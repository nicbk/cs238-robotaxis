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
9. ~~Uniform exchange rate between fare and time-on-road cost.~~
   Superseded by item 11.
10. ~~Unserved requests charged as part of time-on-road cost.~~ Superseded
    by item 12.
11. **The fare is much larger than the time-on-road cost** (2026-11-03).
    The ratio is balanced so that robotaxis prefer to seek passengers,
    staying on the road near high-demand areas, over hiding in depots that
    are further away.
12. **Individual costs and rewards** (2026-11-03). Each free robotaxi is
    charged only for the time it individually spends driving around. Each
    robotaxi earns its own reward for successfully delivering a passenger.
    There is no charge for requests left unserved. The only shared reward
    is in the conflict resolver (tie-breaker), which is trained on the sum
    of the competing robotaxis' rewards (item 7).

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
- **Common unit for fare and cost.** The fare is in straight-line distance
  and the cost is in time. Proposal: express the fare as time, the
  straight-line distance divided by a fixed reference speed, then multiply
  it by the fare-to-cost ratio of item 11.

## Open questions (nobody has decided)

- **The fare-to-cost ratio** (item 11) is a tuning value, awaiting review.
  It must be high enough that robotaxis do not hide in depots at peak
  demand, and low enough that idling in a depot still pays off when demand
  is low. Otherwise the fleet roams all night and the depot decision has no
  effect. Proposed check, stated as an outcome: the share of the fleet
  idling in depots is high in the early morning and low at the rush-hour
  peaks.
- **Overlap between terms.** "Requests served" and the per-trip fare both
  reward completed trips. Are both needed?
- **Cancellations.** Does the robotaxi objective penalise a passenger who
  cancels and drives instead, beyond the lost service?
