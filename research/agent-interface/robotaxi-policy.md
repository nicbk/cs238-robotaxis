# Robotaxi policy

One learned policy, run simultaneously by every robotaxi on the road.
Nothing here is built yet. The scripted policy it replaces after the first
training phase is in
[../learning-methods/scripted-robotaxi-policy.md](../learning-methods/scripted-robotaxi-policy.md).

## Stated by the author (2026-11-03)

1. **Jointly optimises** request matching, turns at junctions (including
   tunnel use), and moving to and from depots.
2. **Segment.** A *segment* is a start point on the map, an end point on
   the map, and the straight-line (Euclidean) distance between them.
3. **Passenger requests.** When a robotaxi is not carrying a passenger, it
   observes a set (an unordered collection) of passenger requests. Each
   request carries its associated segment: from the passenger's start
   location to their destination.
4. **Accepting.** At each time step, the robotaxi decides whether to pick up
   a passenger, and if so which one. When it accepts, the human's
   observation updates automatically to show that the request has been
   satisfied, and the human enters the waiting phase.
5. **Conflicts.** If several robotaxis accept the same passenger, their
   communicable states are passed through a small transformer to a
   variable-width classifier with one category per competing robotaxi. The
   output is a distribution, and the robotaxi with the highest probability
   wins the passenger. This network is trained end-to-end with the robotaxi
   policy.
6. **Commitment.** A robotaxi that accepts a passenger is committed to
   picking them up. It has no action for reneging.
7. **Routing.** The policy learns to find routes itself, instead of
   computing A*. It is sampled using MCTS, and observes nearby (visible)
   congestion and the turns available at a junction (see
   [index.md](./index.md)).
8. **Global route information.** Instead of just a Euclidean distance, the
   state at each time step includes the segment from the robotaxi's current
   position to its destination. The destination is the passenger pickup
   point, or the passenger's drop-off point once they have been picked up.
9. **Depots.** The state also includes the segment to the nearest depot.
   The robotaxi can take a committed decision to travel to the nearest
   depot and idle there, where it does not drive around but can still
   accept passengers. Leaving and returning to depots, as part of the
   POMDP, lets the policy optimise the profit (cost) part of its reward.

## Agent's interpretations (proposals, awaiting the author's confirmation)

- **Only robotaxis that are free observe requests and accept.** A robotaxi
  that is committed to a passenger, or carrying one, does not observe
  requests (items 3 and 6).
- **Losing a conflict.** The robotaxis that lose a conflict stay free and
  can accept another passenger at the next step.
- **Communicable state.** Each robotaxi emits a learned vector (from the
  proposal). Item 5 uses it for conflict resolution.

## Open questions (nobody has decided)

- **Which requests a robotaxi sees.** All open requests citywide, or only
  those within some distance? At peak there may be thousands of open
  requests and tens of thousands of robotaxis, and every robotaxi
  attending over every request scales as their product.
- **Do robotaxis observe each other's communicable state in general,** as
  in the proposal, or only inside the conflict resolver?
- **Training the conflict resolver.** Taking the maximum of a distribution
  is not differentiable, so it cannot be trained end-to-end by plain
  backpropagation. A standard alternative is to *sample* the winner from
  the distribution and train the resolver as a stochastic action with the
  fleet's policy-gradient signal. Another is a Gumbel-softmax relaxation.
  Which one, and what reward does the resolver see: the fleet's total?
- **Shared or individual reward.** A conflict resolver that hands passengers
  to the best-placed robotaxi implies the robotaxis cooperate on one fleet
  reward. Is the reward shared across the fleet, or per robotaxi?
- **Fair comparison with the scripted policy.** The scripted policy's A*
  uses average speeds on every segment in the city. The learned policy only
  sees congestion within its sensing radius. That information gap
  disadvantages the learned policy against its baseline, and should be
  stated whenever the two are compared.
