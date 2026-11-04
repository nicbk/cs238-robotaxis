# Testing and QA

How the simulator, policies, and pipelines are tested. Status: **accepted by the author (2026-11-04: "conventions make sense so far").**

## Conventions

1. **pytest** (9.2.0), with pytest-xdist (3.8.0) for parallel CPU tests and
   hypothesis (6.170.14) for property tests on pure functions.
2. **Three tiers, selected by markers:**
   - *default*: CPU, seconds. Runs on small hand-built networks (a few
     junctions, a grid). Runs on every commit and in CI.
   - *city*: the full San Francisco network. Minutes, on CPU in this
     session. Run before any paid run.
   - *gpu*: CUDA paths, run by hand on a free Colab runtime where possible.
3. **Checks with known answers for the simulator** (AGENTS.md, "Use checks
   with known answers"):
   - *conservation*: vehicles entering the network equal vehicles that
     left plus vehicles still on it, at every step;
   - *free flow*: on an empty network, a trip's time equals the sum of
     segment length divided by speed limit (plus signal waits);
   - *capacity*: a segment never discharges faster than its flow capacity,
     and never holds more than its storage capacity;
   - *signals*: a red movement discharges nothing;
   - *one-way*: no vehicle ever traverses a one-way segment against its
     direction;
   - *reference*: on a small network with the same demand, link flows and
     travel times agree with UXsim (see
     [../simulation/simulator-engine.md](../simulation/simulator-engine.md))
     within a stated tolerance.
4. **Checks with known answers for the policies:**
   - the scripted robotaxi policy delivers every passenger on an
     uncongested network;
   - the A* route matches networkx's shortest path;
   - a value network can overfit one small batch;
   - with the same seed, a CPU run is bit-identical. Each consumer of
     randomness (demand, each policy, search) has its own generator derived
     from the run seed (AGENTS.md, "An order you did not choose").
5. **Pre-flight for paid runs:** a paid job starts only after the default
   and city tiers pass, and after the same code path has run in this session
   with a tiny config.
6. **CI:** GitHub Actions on CPU runners. It runs the default tier, Ruff,
   basedpyright, and Gitleaks, with Actions pinned by commit SHA, a
   read-only token, and no cloud credentials. Coverage is not gated.

## Open questions (nobody has decided)

- The tolerance for agreement with UXsim. The test uses 10% (agent's
  choice); measured agreement is within 1.5%
  ([../simulation/queue-simulator.md](../simulation/queue-simulator.md)).
