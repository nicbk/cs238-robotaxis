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
   policy. *Updated 2026-11-03:* the winner is **sampled** from the
   distribution (not the maximum), and the resolver is trained as a
   stochastic action.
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
10. **Requests are citywide** (2026-11-03). Every free robotaxi observes
    every open request, so the cost scales as robotaxis × requests.
    Acceptance decisions are made only every few seconds (2026-11-03), not
    every simulation step, to keep that cost down.
11. **A free robotaxi keeps driving** (2026-11-03). A robotaxi with no
    passenger continues down the road it is on and takes some road at each
    junction (its turn actions). It can also take the action to return to
    a depot.
12. **Visited segments** (author's proposal, 2026-11-03, "what if"). The
    robotaxi's state contains the segments it has visited while executing a
    trip one-way, so that it retains knowledge of previously visited areas
    of the map. Aimed at the information gap with the scripted policy.
13. **No omniscient traffic knowledge** (2026-11-03). Robotaxis cannot know
    traffic everywhere, and an information gap with the scripted A*
    remains by design.
14. **Fleet-wide information sharing through communicable states**
    (2026-11-03). Each robotaxi shares information in its communicable
    state, and other robotaxis attend to it as part of their observation.
    No bias is added to make that state represent congestion seen
    elsewhere. Whether that information is learned as important is left
    to be seen.
15. **Per-robotaxi reward** (2026-11-03). Each robotaxi has its own reward,
    not a shared fleet reward. See
    [../learning-methods/rewards.md](../learning-methods/rewards.md).

## Agent's interpretations (proposals, awaiting the author's confirmation)

- **Only robotaxis that are free observe requests and accept.** A robotaxi
  that is committed to a passenger, or carrying one, does not observe
  requests (items 3 and 6).
- **Losing a conflict.** The robotaxis that lose a conflict stay free and
  can accept another passenger at the next step.
- **Communicable state.** Each robotaxi emits a learned vector (from the
  proposal). Item 5 uses it for conflict resolution.

## Open questions (nobody has decided)

- **Cost of attending to every robotaxi's state** (item 14). If every
  robotaxi attends to every other robotaxi's state at every decision, the
  cost scales as robotaxis². For 10,000 robotaxis that is about 10⁸ pairs
  per decision round (*illustrative fleet size*). Limiting it to
  acceptance rounds every few seconds, or to the nearest robotaxis, would
  bound it.
- **Which reward trains the conflict resolver?** With per-robotaxi rewards
  (item 15), each competing robotaxi gains from winning. The resolver is
  one shared component. Candidates: the sum of the competing robotaxis'
  rewards, or the fleet total. Training it on the winner's reward alone
  gives it no signal about what the losers forgo.
- **Meaning of "one-way" in item 12.** Is the visited-segment memory kept
  for the current trip only (cleared at each new acceptance), or does it
  accumulate across trips?
- **Freshness of remembered congestion.** Remembered segments describe
  congestion as it was when visited, while the scripted A* uses current
  speeds everywhere. Memory narrows the gap but does not close it.
- **Fair comparison with the scripted policy.** The scripted policy's A*
  uses average speeds on every segment in the city. The learned policy only
  sees congestion within its sensing radius. That information gap
  disadvantages the learned policy against its baseline, and should be
  stated whenever the two are compared. Items 12 and 14 narrow it, and
  item 13 accepts that it remains.
