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

5. **Names for the report** (author, 2026-11-17): the `aligned` runs at a
   3-minute parking time are **E0** (no tunnel) and **E1** (tunnel), and
   their dispatch is called **"Learned"**, so the scripted baselines keep
   the names S0 and S1.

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

Next: the aligned rule was built and run (below). Option B (RL value
function) is not decided.

## Results: aligned dispatch (2026-11-17)

The author asked for the objective to be fixed ("why not fix that",
2026-11-16). Policy `aligned`: as `mean`, but a robotaxi is offered only if
expected pickup + ride under the belief beats the expected drive plus P,
the parking-and-walk time in the rule (3, 5 or 8 minutes; the 5-minute
value is unsourced in its walking part). Code `5a95125`. Same held-out
window; 0 unfinished trips in every run. Columns score every run at each
P (seconds, S0 / S1):

| Policy | Mean, P = 0 (S0 / S1) | P = 3 | P = 5 | P = 8 | Robotaxi trips | Wait (s) | Tunnel trips |
|---|---|---|---|---|---|---|---|
| scripted | 759.3 / 739.3 | 892.7 / 870.7 | 981.7 / 958.2 | 1115.1 / 1089.5 | 20,417 / 21,337 | 336 / 335 | 2,907 |
| mean | 800.4 / 771.0 | 921.3 / 887.6 | 1001.9 / 965.3 | 1122.9 / 1082.0 | 25,905 / 27,784 | 427 / 420 | 3,650 |
| plugin | 807.6 / 773.0 | 928.9 / 889.9 | 1009.7 / 967.8 | 1131.0 / 1084.6 | 25,742 / 27,676 | 427 / 422 | 3,680 |
| aligned_p3 | 709.3 / 665.3 | 821.4 / 777.3 | 896.1 / 852.0 | 1008.1 / 964.1 | 29,789 / 29,780 | 146 / 152 | 6,840 |
| aligned_p5 | 747.9 / 703.7 | 858.4 / 814.4 | 932.0 / 888.3 | 1042.4 / 999.0 | 30,496 / 30,364 | 261 / 266 | 6,809 |
| aligned_p8 | 790.3 / 749.6 | 907.4 / 863.9 | 985.4 / 940.1 | 1102.5 / 1054.4 | 27,580 / 28,803 | 375 / 376 | 5,073 |

- Scored at the P in its own rule, aligned beats scripted on both
  networks: P = 3: −71.3 / −93.4 s; P = 5: −49.7 / −69.9 s;
  P = 8: −12.6 / −35.1 s.
- Tunnel effect (S1 − S0) at the rule's P: aligned −44.1 / −43.7 / −48.1 s
  (P = 3 / 5 / 8), against scripted −22.0 / −23.5 / −25.6 s.
- A stricter rule scores better even at a larger P (e.g. the P = 3 rule
  scored at P = 8: 1,008.1 / 964.1 s, against the P = 8 rule's 1,102.5 /
  1,054.4 s). Reading (agent's): the per-request rule ignores the
  opportunity cost of committing a robotaxi, which a value function over
  the fleet's future state (option B, RL) would include.
- The car door-to-door means are over different sets of trips in each run
  (not paired); the all-trip means are paired.

## Rerun on today's inputs, with the loop (2026-12-04)

The old container's `data/` was lost, and the pinned network inputs could
not be fetched again unchanged (BBBike republished on 2026-11-29; Nominatim
and two SFMTA datasets changed too). The author chose to rerun the window
comparison on today's inputs, re-pinned in `network/sources.py`, adding the
loop setup L (tunnel-layout.md, "Loop experiment, built"), with a one-hour
limit. To fit it:
- no training-day runs: learned dispatch uses the beliefs recorded on
  2026-11-16 (`RECORDED_BELIEFS` in `experiments/dispatch_window.py`; S0's
  for E0, S1's for E1 and for the loop), fitted on the old network;
- runs: S0, S1, L scripted and learned (3 min parking time in the rule),
  evaluation day 0, 7-8 a.m., same protocol as above; H skipped unless time
  allows.

Results (evaluation day 0, 7-8 a.m., 78,907 travelled trips in every run,
0 unfinished; 3 min parking time added to car trips; one window, one seed):

| Setup | Dispatch | Robotaxi trips | Mean | Median | Wait | Tunnel trips |
|---|---|---|---|---|---|---|
| S0 (no tunnel) | scripted | 20,096 | 904.6 s | 811 s | 338.0 s | 0 |
| E0 (no tunnel) | learned | 29,698 | 821.7 s | 731 s | 146.0 s | 0 |
| S1 (tunnel line) | scripted | 21,419 | 868.2 s | 790 s | 333.9 s | 3,012 |
| E1 (tunnel line) | learned | 29,956 | 772.9 s | 707 s | 151.6 s | 6,873 |
| L (tunnel loop) | scripted | 22,204 | 850.3 s | 784 s | 334.8 s | 5,650 |
| EL (tunnel loop) | learned | 28,881 | 756.9 s | 702 s | 161.5 s | 11,362 |

- Tunnel line (S1 − S0 / E1 − E0): −36.4 / −48.8 s.
- Closing the loop (L − S1 / EL − E1): −17.9 / −15.9 s; tunnel trips
  +2,638 / +4,489.
- Learned against scripted: −82.9 s (no tunnel), −95.3 s (line),
  −93.4 s (loop).
- The S1 warm-up hit its 40-minute hard stop once (three warm-ups at once)
  and was rerun alone; S1's learned window ran beside its scripted one.
- These replace the window table above as the comparison on one network.

## Log

- 2026-11-17: aligned dispatch at P = 3, 5 and 8 on both networks.
- 2026-11-16: built. Scripted training and evaluation windows, then
  `mean` and `plugin` on both networks. The H window was skipped for time;
  the full-day H run is the reference. A pre-push test suite running
  alongside slowed the training windows about 4x and was stopped.
