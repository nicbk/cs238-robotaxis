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

## Results (2026-11-16; evaluation day 0, 7-8 a.m. window, one seed: preliminary)

Stored under `data/results/dispatch_a/<setup>_eval0_<policy>/`
(`summary.json` holds the record: code version, snapshot, belief). Every run
has 78,966 requests and 0 unfinished trips. Code: commits `e115b01` to
`748ddbb`.

| Policy | S0 mean / median | S1 mean / median | Robotaxi trips S0 / S1 | Wait S0 / S1 | Tunnel trips |
|---|---|---|---|---|---|
| scripted | 759.3 / 675 s | 739.3 / 667 s | 20,417 / 21,337 | 335.6 / 335.3 s | 2,907 |
| mean (belief) | 800.4 / 725 s | 771.0 / 716 s | 25,905 / 27,784 | 427.0 / 420.3 s | 3,650 |
| plugin (raw estimates) | 807.6 / 730 s | 773.0 / 715 s | 25,742 / 27,676 | 427.3 / 421.9 s | 3,680 |

Tunnel effect S1 − S0: scripted −20.0 s, predictive (mean) −29.4 s; with
P = 5 / 8 min of parking added to car trips: scripted −23.5 / −25.6 s,
predictive −36.6 / −40.9 s.

Belief fitted on training day 0 (S0: 20,519 legs; S1: 21,365):
β = (0.217, 0.951, −0.0006), σ = 0.245 (S0); (0.319, 0.933, 0.0066),
σ = 0.244 (S1). Actual ≈ 0.95 × quote at the median; staleness has no
effect.

Paired by trip (S0; S1 in brackets):
- 16,146 [16,986] newly served passengers would have driven (669 [650] s)
  and now ride (1,090 [1,023] s, wait about 7 min): +86 [+80] s on the
  all-trip mean.
- Passengers served in both runs wait longer: 321 → 423 [324 → 418] s.
- 10,658 [10,539] no longer served drive instead: −49 [−46] s.
- Drivers gain from lighter traffic: −6.5 [−12.5] s.

Reading (agent's):
- The dispatcher's objective (shortest pickup, serve anyone quoted 10
  minutes or less) is not the evaluation's (door-to-door time). In this
  model a robotaxi trip with a 7-minute wait is slower than driving unless
  parking costs more than about 7 minutes, so serving more people raises
  the mean.
- The tunnel is worth about 47% more under chained dispatch.
- The learned belief beats raw estimates by 7.2 s (S0) and 2.0 s (S1).

Next (not decided): offer a robotaxi only when the passenger's expected
door-to-door time under the belief beats the estimated drive plus P (the
expected-utility rule on the evaluation's objective); the RL version
(option B).

## Log

- 2026-11-16: built. Scripted training and evaluation windows, then
  `mean` and `plugin` on both networks. The H window was skipped for time;
  the full-day H run is the reference. A pre-push test suite running
  alongside slowed the training windows about 4x and was stopped.
