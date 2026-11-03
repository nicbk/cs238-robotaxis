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

About four and a half weeks remain from 2026-11-03 to the final deadline,
with the status update ten days out. Research is held to that budget: a topic is
decided as soon as there is enough evidence to choose, topics the scope does
not need are not opened, and most of the time is left for implementation and
experiments.

## Categories

Status: **proposed by the agent (2026-11-03), awaiting the author's
confirmation.** Started: `simulation/`, `agent-interface/`,
`learning-methods/`, `compute-infrastructure/`.

- [simulation/index.md](./simulation/index.md): which simulator, at which
  level of detail (per vehicle or per road segment), and how a Python
  learner connects to it. Started first because it constrains every other
  category.
- `documentation-conventions/`: format of research, feature, and
  experiment documents.
- `scenario-and-data/`: the San Francisco road network, adding tunnels and
  their entry and exit points, and travel-demand data.
- [agent-interface/index.md](./agent-interface/index.md): observations
  and actions for robotaxi and human agents.
- `evaluation/`: metrics (route travel times by time of day), seeds, and
  how training and evaluation scenarios are kept apart.
- [learning-methods/index.md](./learning-methods/index.md): rewards, the
  scripted robotaxi policy, tree search, and the training schedule.
- [compute-infrastructure/index.md](./compute-infrastructure/index.md): the
  compute budget (300 Colab Pro units), free compute, and the cost model.
- `experiment-tracking/`, `coding-conventions/`, `testing-qa/`,
  `project-management-conventions/`, `licensing/`: engineering practice.
