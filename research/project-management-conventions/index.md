# Project management conventions

How work is split into `features/`, tracked, committed, and scheduled.
Status: **accepted by the author (2026-11-04: "conventions make sense so far").**

## Conventions

1. **Units of work** are features (a thin end-to-end slice) or experiments.
   Each is a folder `features/<kebab-case-slug>/` with:
   - `description.md`: what it does and why;
   - `acceptance.md`: acceptance criteria written as outcomes (AGENTS.md,
     "A requirement stated as a property"). For an experiment: hypothesis,
     metric, seeds, training and evaluation days;
   - `status.md`: `Not started`, `In progress (<date>)`, or
     `Complete (<date>, commit, run keys)`, plus a dated log;
   - `research.md`: links to the decided research it builds on.

   An experiment's folder also holds its experiment report. If a unit needs
   a decision that `research/` lacks, it is made in `research/` first.
2. **Definition of done** (the same for every unit): acceptance criteria
   met by running it the intended way, tests pass, traceable to research,
   and no regressions.
3. **Commits** follow
   [Conventional Commits 1.0.0](https://www.conventionalcommits.org/en/v1.0.0/),
   for example `feat(sim): ...` or `fix(demand): ...`. A change that
   invalidates cached results is marked breaking (`!`).
4. **Work on `main`** (author, 2026-11-04). There are no feature branches.
   Pull before starting, and push only after the checks pass. Never
   force-push `main`.
5. ~~**Schedule**, working back from the deadlines.~~ Not used (author,
   2026-11-04): the author works at their own pace, with no artificially
   spread-out timeline. The only fixed dates are the course deadlines in
   [../index.md](../index.md). The proposed table is kept below for the
   record.

| By | Work | Must exist at the end |
|---|---|---|
| 2026-11-05 | Remaining research: scenario and data, evaluation | Tunnel layout, depots, fleet size, demand fit, metrics decided |
| 2026-11-12 | Simulator core, network build, scripted robotaxi policy, scripted human baseline | A full-city day runs on CPU with scripted policies; its speed and cost are measured |
| 2026-11-13 | *Status update due (written by the author)* | |
| 2026-11-20 | Human policy (phase 1), robotaxi policy (phase 2) | Trained policies with run records |
| 2026-11-26 | Phases 3–4, whole-day evaluations with and without tunnels | Results tables and figures, several seeds |
| 2026-11-27 | **Experiment cut-off** | No new paid runs |
| 2026-12-04 | *Final report due (written by the author)* | Figures and tables from the experiment reports |

