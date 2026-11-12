# Compute infrastructure

The compute budget, where jobs run, and what experiments cost. Status:
**budget stated by the author (2026-11-03). Everything else is evidence and
proposals awaiting review.** The rules for spending are in
[AGENTS.md](../../AGENTS.md), "Spending money is a decision".

## Budget (stated by the author, 2026-11-03)

- **300 Colab Pro compute units.**
- The cost of running experiments is paramount, and the author cannot
  afford to spend much money.

## Scale decisions (author, 2026-11-03)

1. **Simulate all traffic in the whole city.** No population sampling,
   because all traffic together determines congestion.
2. **Train on batches of 1–2 hour windows** of the day, each a full-city
   simulation. **Evaluate on the whole day.** This holds as long as it
   does not take too long and is cheap. That condition is checked with
   measured costs once the simulator exists.
3. **Shallow search,** with no search at junctions that have one sensible
   exit. The starting values are 8 search simulations per decision and a
   lookahead of 2–3 junctions (agent's suggestion, accepted 2026-11-03),
   to be adjusted once measured.
4. **Windows start from per-phase snapshots** of a whole-day run (see
   [../learning-methods/training-schedule.md](../learning-methods/training-schedule.md),
   item 8).

## What the units buy (third-party figures, not official)

Colab does not publish per-hour rates. A table checked in March 2026 lists
about 1.19 units/hour for a T4, 1.71 for an L4, 5.40 for an A100 40 GB, and
7.52 for an A100 80 GB, and notes that rates fluctuate
([McCormick](https://mccormickml.com/2024/04/23/colab-gpus-features-and-pricing/)).
At those rates, 300 units is about 250 T4-hours or 55 A100-hours. Several
sources say units expire 90 days after purchase
([NC State software page](https://software.ncsu.edu/google-colab-pro-colab-pro)).
The live rate is shown in Colab's Resources panel, and that panel is what
counts. The author's remaining units and expiry dates are not yet checked.

## Free compute

- **This cloud session:** 4 CPUs and 15 GB RAM. It runs the simulator's
  development and the small-scale checks ("Shake out problems for free
  first").
- **Stanford FarmShare.** The course recommends it "should your compute
  requirements exceed the capacity of your personal machines"
  ([AA228 final project page](https://aa228.stanford.edu/final-project/)).
  It has GPU nodes for coursework, which must be requested explicitly
  (`sbatch --partition=gpu --qos=gpu --gres=gpu:1`)
  ([FarmShare docs](https://docs.farmshare.stanford.edu)). Whether it is
  free, and its queue limits, are *not yet verified*.
- **Kaggle** gives weekly free GPU hours. The often-quoted figure is 30
  hours, but it is not official.

## Cost model (agent's estimate, 2026-11-03)

From [../simulation/simulator-engine.md](../simulation/simulator-engine.md):

| Scale | Turn decisions per simulated day | Value-network evaluations per day (32 searches each) | CPU-hours per day, network only |
|---|---|---|---|
| Full (all ~2M trips) | 1–2.5 × 10⁸ | 4–8 × 10⁹ | ~1–2 |
| 10% sample (rejected) | 1–2.5 × 10⁷ | 4–8 × 10⁸ | ~0.1–0.2 |

These leave out the simulator itself and the training updates. They also
assume each phase needs many simulated days, and how many is not known.

## Window cost estimate (agent, 2026-11-03, to be measured)

A 2-hour window at peak holds about 60,000 vehicles × 2 h = 120,000
vehicle-hours, so roughly 2–4 × 10⁷ turn decisions. With 8 search
simulations per decision (an *illustrative* "shallow" value), that is
about 1.5–3.5 × 10⁸ network evaluations. At the measured 1.3 M per second
on this session's CPUs, that is about 2–4.5 minutes. Simulator steps and
training updates come on top, and a GPU should be faster. How many windows
a training phase needs is unknown. The first real measurement replaces this
estimate.

## Measured: one scripted full day on CPU (2026-11-05)

Setup H (every human drives), evaluation day 0, 1.30M requests, on this
cloud session (4 CPUs, PyTorch 2 threads, 4 routing worker processes): 67
minutes of wall clock (4,041 s), of which 39 minutes (2,355 s) computing
routing tables; peak 29,755 vehicles on the road. Cost $0 (session CPU).
Record: `data/results/full_day/37413ece.../record.json`, uploaded to the
results repository. Left at PyTorch's default thread count, the same run
slowed about tenfold whenever a second job shared the CPUs
(`experiments/process.py`).

Updated 2026-11-12, same machine, after the network and simulator fixes
(package tree `242e74db`): H 3,257 s, S0 6,099 s, S1 6,258 s of wall clock
per simulated day; routing tables take most of the robotaxi runs (4,272 s
and 4,339 s). Cost $0. Peak memory not yet measured.

## Ways to cut cost (options considered, 2026-11-03)

1. ~~**Simulate a sample of trips.**~~ Rejected by the author: all traffic
   is simulated. Agent-based traffic models routinely
   simulate a fraction of the population and scale road capacities to
   match. In MATSim the flow capacity factor is the sample share, and the
   storage factor is the sample share raised to the power 0.75
   ([MATSim FAQ](https://github-wiki-see.page/m/matsim-org/matsim-code-examples/wiki/faq-48955430)).
   A 2025 MATSim study finds a 10% sample is about the minimum for
   meaningful results, with 1% and 5% deviating most
   ([MUM 2025 abstract](https://matsim.org/conferences/mum2025/abstracts/MUM25_paper_30.pdf)).
   Another study cites 25% or more as preserving most urban traffic
   statistics ([Winnipeg study](https://arxiv.org/pdf/2410.11416)). The
   fleet size would be scaled by the same share.
2. **Train on time windows, evaluate on full days.** Training episodes
   could be windows (for example, one to two simulated hours) sampled
   across the day. Evaluation still runs whole days. *Adopted (scale
   decision 2).*
3. **Search less.** *Adopted (scale decision 3).* Use fewer search simulations per decision, or search
   only at junctions with more than one sensible exit.
4. **Develop on a small district first,** for example the Financial
   District and SoMa, before running the whole city. *Not decided:* a
   development step only, since experiments run the whole city.

## Open questions (nobody has decided)

- Whether FarmShare is free and has usable GPU availability for this
  project.
- The cost of one training phase, once the simulator's own speed is
  measured.
