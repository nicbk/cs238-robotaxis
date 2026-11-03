# Compute infrastructure

The compute budget, where jobs run, and what experiments cost. Status:
**budget stated by the author (2026-11-03). Everything else is evidence and
proposals awaiting review.** The rules for spending are in
[AGENTS.md](../../AGENTS.md), "Spending money is a decision".

## Budget (stated by the author, 2026-11-03)

- **300 Colab Pro compute units.**
- The cost of running experiments is paramount, and the author cannot
  afford to spend much money.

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
| 10% sample | 1–2.5 × 10⁷ | 4–8 × 10⁸ | ~0.1–0.2 |

These leave out the simulator itself and the training updates. They also
assume each phase needs many simulated days, and how many is not known.

## Ways to cut cost (for the author to decide)

1. **Simulate a sample of trips.** Agent-based traffic models routinely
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
   across the day. Evaluation still runs whole days.
3. **Search less.** Use fewer search simulations per decision, or search
   only at junctions with more than one sensible exit.
4. **Develop on a small district first,** for example the Financial
   District and SoMa, before running the whole city.

## Open questions (nobody has decided)

- Which of the options above, and at what sample share.
- Whether FarmShare is free and has usable GPU availability for this
  project.
- The cost of one training phase, once the simulator's own speed is
  measured.
