# Experiment A: predictive dispatch with a learned travel-time belief

The canonical design of experiment A. Code:
`src/cs238_robotaxis/policies/predictive_dispatch.py`, run by
`src/cs238_robotaxis/experiments/dispatch_window.py`. Status: **decided by
the author (2026-11-16, "yes"); built; runs in progress.**

## Why (discussion, 2026-11-16)

From the scripted full days (facts in
[../evaluation/midpoint-facts.md](../evaluation/midpoint-facts.md)):
- from 6 a.m. to 8 p.m. the fleet is saturated;
- the pickup wait (about 290 s) is about two thirds of S1's gap to H;
- the tunnel's gain to riders (225 s faster rides) is mostly cancelled by
  that wait;
- 97% of requests have a robotaxi dropping off within 500 m in the next
  2 minutes, while the scripted dispatcher only assigns free robotaxis.

The author rejected learned admission, repositioning and human mode choice
as having too little headroom, and asked for decision making that could use
the tunnel efficiently.

## Decided by the author (2026-11-16)

1. **Only the dispatcher changes.** Humans, routing, demand and network are
   as in S0/S1.
2. **Busy robotaxis about to finish are candidates.** A request can be
   queued on them.
3. **Candidates are compared by predicted pickup time,** under a belief
   over the simulator's travel-time estimates that is learned on a training
   day. This is a Bayesian linear regression, and each request gets one
   maximum-expected-utility choice. It is a myopic policy, not RL; the RL
   version (option B, values learned by TD) is for the final report.
4. **The comparison:** the tunnel effect under predictive dispatch against
   the scripted tunnel effect, on held-out 7-8 a.m. windows of evaluation
   day 0.

## Agent's choices as built (awaiting review)

- Features: x = [1, log(estimate s, at least 10), time since the last
  route refresh / 300 s]. The "queued" and "in tunnel" flags proposed in
  the discussion were dropped, because the trip ledger does not record
  them.
- Prior: β ~ N([0, 1, 0], σ²(0.01 I)⁻¹), σ² ~ Inverse-Gamma(1, 1).
- Training data: robotaxi pickup legs from the scripted 7-8 a.m. window of
  training day 0, pairing the quoted ETA with the actual pickup time.
  Cancelled legs are excluded, a small bias towards faster legs. The same
  belief is applied to a busy robotaxi's remaining ride.
- Candidates: 8 nearest free, 8 nearest busy (by drop-off point, estimated
  finish within 300 s, no passenger queued), and the nearest depot with an
  idle robotaxi. 64 Monte Carlo samples per leg.
- Policies: `mean` (main), `risk` (80th percentile), `plugin` (raw
  estimates), `routed` (raw estimates, no busy candidates).
- The quote shown to the human is the raw estimate of the chosen
  candidate, as in the scripted runs.
- A queued passenger cancels if the rest of the ride plus the drive to them
  exceeds 600 s.
- Windows: 7:00-8:00 a.m. from the saved 7:00 states, every trip run to
  completion, 2 routing workers per run.

## Results

Not yet in: see `data/results/dispatch_a/` and the log below.

## Log

- 2026-11-16: built; scripted training and evaluation windows launched.
