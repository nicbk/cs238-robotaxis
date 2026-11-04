# Days, seeds and statistics

How training and evaluation days are kept apart, how many are run, and how
a difference between two arms is judged. Status: **decided by the author
(2026-11-04)**, except the items under open questions.

## Decided by the author (2026-11-04)

1. **10 evaluation days per setup, and at least one training run per city
   to start** ("Sure"; proposals 4 and 5). Not built yet.
2. **The other proposals are accepted** (author, 2026-11-04: "yes"): a day
   is a demand seed; separate `train/` and `eval/` seed namespaces,
   asserted in code; demand on its own generator, so every setup sees the
   same requests on a given day; 95% paired bootstrap intervals; the
   Friday-level stress day kept for after the milestone. Not built yet.

## Evidence

- **Deep RL results vary with the random seed**, and conclusions drawn
  from a few seeds can be wrong; Henderson et al. ran 5 seeds per
  evaluation and report mean and standard error
  ([Henderson et al., "Deep Reinforcement Learning that Matters", AAAI 2018, arXiv:1709.06560](https://arxiv.org/pdf/1709.06560);
  search summary). Colas et al. report that the papers Henderson et al.
  reviewed used 5 seeds or fewer
  ([arXiv:1806.08295](https://arxiv.org/abs/1806.08295); search summary).
- **With few training runs, report interval estimates.** Agarwal et al.
  recommend stratified bootstrap confidence intervals, which work with
  about 3–10 runs, and the interquartile mean; their `rliable` library
  implements them
  ([Agarwal et al., NeurIPS 2021, arXiv:2108.13264](https://arxiv.org/abs/2108.13264);
  abstract and library documentation only).
- **Common random numbers.** Comparing two simulated systems on the same
  random inputs makes their outputs positively correlated and narrows the
  confidence interval of their difference, analysed with a paired
  interval; using the same seed is not enough by itself, the streams must
  be synchronised
  ([Georgia Tech ISyE 6644, "Comparing Systems"](https://www2.isye.gatech.edu/~sman/courses/6644/Module10-ComparingSystems-201128.pdf);
  [Wikipedia, Variance reduction](https://en.wikipedia.org/wiki/Variance_reduction);
  search summaries).

## Agent's proposals (all accepted 2026-11-04)

1. **A "day" is a demand seed.** Demand is fixed by the decided model, so
   two days differ only in the random draws: how many requests, and where
   they start and end. Signal offsets belong to the city, not the day:
   they are drawn once per scenario and are the same in training,
   evaluation and every arm.
2. **Training and evaluation days come from separate namespaces.** Each
   seed is derived from the run seed and a label, `train/<i>` or
   `eval/<j>`, by hashing, so the two sets cannot overlap. The code
   asserts it, and every run record lists the day seeds it used (AGENTS.md,
   "Keep training and evaluation apart").
3. **Demand has its own generator**, separate from the policies' and the
   search's, so a given evaluation day has exactly the same requests in
   every arm. This is common random numbers: arms are compared on the same
   days, as paired observations.
4. **10 evaluation days per arm.** To be revised once a simulated day's
   cost is measured.
5. **Training runs:** at least 1 per world for the milestone, reported as
   preliminary; 3 per world if the budget allows, the low end of what
   Agarwal et al. say their intervals need. The number used is always
   stated.
6. **Judging a difference:** for each route in
   [metrics.md](./metrics.md) (all five and all trips, author's decision
   there), the per-day difference between the two
   arms, with a 95% paired bootstrap confidence interval over days (and,
   with several training runs, a stratified bootstrap over runs and days).
   A difference is called an effect only if its interval excludes zero;
   its size is always reported. Per-hour results are shown as curves with
   intervals, without per-hour claims, because testing dozens of
   route-hours would find some differences by chance.
7. **Optional held-out stress day, not for the milestone:** Friday-level
   demand, 31% above Tuesday–Thursday (222,507 against 170,301 ride-hail
   pickups, [demand-fit](../scenario-and-data/demand-fit.md)), which no
   training window has seen.

## Open questions (nobody has decided)

- The bootstrap settings (number of resamples).
- Whether a minimum effect size counts as meaningful (for example a
  minute on R1).
