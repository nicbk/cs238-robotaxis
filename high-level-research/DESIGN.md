# Distributed Robotaxi Agents w/ Subway Access

The project proposal PDF in this directory gives a high-level, approximate overview of what I am thinking for the project.
I've included an `AGENTS.md` in the root directory.
I've also included another directory `other-project` which contains an example
of how the `high-level-research` folder should look, and what the `research`
stage should look like as well.
That layout comes from a CS224W project.
We will follow a similar structure for research for this CS238 project,
but of course this is a different project with different constraints.
That prior project documentation is given mainly to bootstrap the research
stage for this project.

* We should have a tidy way to organize and record experimental runs.
This way we can easily compare baseline methods against each iteration of experimental attempt.

Eventually I will delete the `other-project` folder.
Thus, any research we do for this new project must be self contained,
and any decisions must be restated here without assuming any existence
of the prior `other-project` folder.

## Agentic Workflow

We need to be principled in how we do research and implementation of both the codebase and experiments.
Thus, we should establish sane conventions to ensure a maintainable, readable, and extensible codebase.

Thus, as a first stage we need to research how to implement the above constraints specified in the high-level overview section in a `research` folder.

Then, we can map out concrete tasks in a `features` folder.

Then, we can implement features.

Remember that there is an `AGENTS.md` file in the root directory which establish critical agent guidelines to follow.