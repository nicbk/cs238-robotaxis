# Rewards

Nothing here is built yet.

## Stated by the author (2026-11-03)

1. **Human:** minimise their own travel time.
2. **Robotaxi:** a combination of:
   - minimising passenger wait plus ride time;
   - maximising the number of requests served;
   - maximising profit. At every state, profit could perhaps be modelled
     as the total number of passengers being serviced, counted from when
     the request is accepted to when the passenger is dropped off, minus
     the total number of robotaxis out on the road.

## Agent's interpretations (proposals, awaiting the author's confirmation)

- **"Vehicles out on the road" means robotaxis not idling in a depot.** A
  robotaxi travelling to a depot counts; one parked in a depot does not.
- **The profit term is per time step,** so summed over an episode it equals
  passenger-time in service minus robotaxi-time on the road.

## Open questions (nobody has decided)

- **Weights** between the three robotaxi terms.
- **The profit term rewards slow service.** Counting passengers in service
  from acceptance to drop-off means a passenger who takes longer to deliver
  earns more profit. That works against the wait-plus-ride-time term, and
  depending on the weights the policy could profit from driving slowly or
  taking long routes. A fare paid once per completed trip, perhaps scaled
  by the trip's straight-line distance, would reward serving without
  rewarding delay.
- **Overlap between terms.** "Requests served" and "passengers in service"
  both reward serving passengers. Are both needed?
- **Shared or individual robotaxi reward.** See
  [../agent-interface/robotaxi-policy.md](../agent-interface/robotaxi-policy.md).
- **Cancellations.** Does the robotaxi objective penalise a passenger who
  cancels and drives instead, beyond the lost service?
