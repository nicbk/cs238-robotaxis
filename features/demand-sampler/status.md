# Demand sampler: status

**Complete (2026-11-04).** Commit and model key in the last log entry.

## Log

- 2026-11-04: planned with the author; the author said to build it directly
  ("yes"), all of it having been decided in research.
- 2026-11-04: built `src/cs238_robotaxis/demand/` (fit, model, sampler, day
  seeds). The interpolation mechanism follows the agent's proposal in
  research/scenario-and-data/demand-fit.md, which the author has not yet
  confirmed; it is isolated in `periods.period_blend` and
  `time_profile.rate_knots`.
- First fit (dirty tree), 3 min on 4 CPUs: 981 zones all inside a district;
  1,730,810 car trips per day; district flows matched exactly by the
  origin-dependent destination weights; origin district shares within
  1.2-1.7% (total variation) of their targets. Mixture components: 64, the
  largest candidate; held-out log-likelihood per point -18.33 (8), -18.24
  (16), -18.20 (32), -18.16 (64), and in a separate check -18.13 (128),
  -18.11 (256): still rising, by less each doubling. Open question.
- 8 default-tier tests pass (periods, peak shares, rate integral and
  smoothness, IPF, weight recovery, day seeds, Poisson counts, same seed
  same requests).
- 2026-11-04: a deprecated shapely call produced 993 warnings during the
  fit; replaced. Fitted from the clean tree at commit `55b467e`: model key
  `7d1c1f42502966af92a53be9009db5ab735586d044d7c756990e689e2ef19bce`, 153 s. City-tier checks on one sampled evaluation day pass
  (total, peak shares, district flows per period, trips staying in their
  district); measurements in research/scenario-and-data/demand-fit.md.
  72 default-tier and 12 city-tier tests pass. All acceptance criteria are
  met. The interpolation mechanism still awaits the author's confirmation.
