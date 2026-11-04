# Research

This directory holds researched decisions that the `features/` plan and the
implementation build on. Each category is a folder, so concerns within it
can be split into their own file or subfolder as they grow (see
[AGENTS.md](../AGENTS.md)). Decisions are written from web-search findings
with linked sources, not from built-in knowledge (AGENTS.md, "Research over
recall"). Categories are researched and decided incrementally.

The project's goals are in [DESIGN.md](../high-level-research/DESIGN.md) and
the proposal PDF beside it. The course's requirements and rubric are in
[course-requirements.md](./course-requirements.md).

## Project facts (stated by the author, 2026-11-03)

- One-person project (author: Nicolas Kennedy).
- Deadlines: project status update 2026-11-13, final project 2026-12-04.
- No required experiment interface (no Colab requirement). The interface is
  chosen on its merits during research.

## Time budget

The author works at their own pace (2026-11-04), with no timeline beyond
the course deadlines. A research topic is decided as soon as there is
enough evidence to choose, and topics the scope does not need are not
opened, so that most of the time goes to implementation and experiments.

## Sources

[sources.md](./sources.md) lists every external source the research uses,
for the status update and final report.

## Next steps

See [next-steps.md](./next-steps.md) for the current state and what to do
next.

## Categories

The category list was proposed by the agent (2026-11-03) and the order of
work was accepted by the author (2026-11-03). Each index says what is
decided and what is still a proposal.

### Conventions

- [documentation-conventions/index.md](./documentation-conventions/index.md):
  format of research, feature, and experiment documents. *Accepted (2026-11-04).*

### The model

- [simulation/index.md](./simulation/index.md): the simulator, its world
  model, demand, the road network, and the engine. *Mostly decided.*
- [agent-interface/index.md](./agent-interface/index.md): observations and
  actions for robotaxi and human agents. *Mostly decided.*
- [learning-methods/index.md](./learning-methods/index.md): rewards, the
  scripted robotaxi policy, tree search, and the training schedule.
  *Mostly decided.*
- [scenario-and-data/index.md](./scenario-and-data/index.md): tunnel
  routes and their entry and exit points, depots, fleet size, and fitting
  the demand mixtures to data. *Started (2026-11-04); tunnel layout
  proposed.*
- [evaluation/index.md](./evaluation/index.md): metrics (route travel
  times by time of day), comparisons, seeds, and keeping training and
  evaluation days apart. *Proposed (2026-11-04), awaiting the author.*

### Infrastructure and engineering practice

- [compute-infrastructure/index.md](./compute-infrastructure/index.md): the
  compute budget (300 Colab Pro units), free compute, and the cost model.
- [experiment-tracking/index.md](./experiment-tracking/index.md): configs,
  cache keys, run records, and hard stops. *Accepted (2026-11-04).*
- [coding-conventions/index.md](./coding-conventions/index.md): Python 3.12,
  uv, PyTorch, Ruff, basedpyright, jaxtyping. *Accepted (2026-11-04).*
- [testing-qa/index.md](./testing-qa/index.md): test tiers and checks with
  known answers. *Accepted (2026-11-04).*
- [project-management-conventions/index.md](./project-management-conventions/index.md):
  feature folders, commits, and the schedule. *Accepted (2026-11-04).*
- `licensing/`: what OSM (ODbL) and the other components require. *Not
  started.*
