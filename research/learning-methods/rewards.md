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

## Agent's interpretations (proposals, awaiting the author's confirmation)

- **"Time on the road" means time not idling in a depot.** A robotaxi
  travelling to a depot counts; one parked in a depot does not. The cost is
  charged every step, per robotaxi on the road.
- **The fare is paid at drop-off,** with the straight-line distance taken
  from the passenger's origin to their destination.

## Open questions (nobody has decided)

- **Weights** between the three robotaxi terms, and inside the profit term
  between the fare and the time-on-road cost (the exchange rate between
  distance served and robotaxi time).
- **Overlap between terms.** "Requests served" and the per-trip fare both
  reward completed trips. Are both needed?
- **Shared or individual robotaxi reward.** See
  [../agent-interface/robotaxi-policy.md](../agent-interface/robotaxi-policy.md).
- **Cancellations.** Does the robotaxi objective penalise a passenger who
  cancels and drives instead, beyond the lost service?
