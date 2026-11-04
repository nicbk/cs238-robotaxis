# Project skeleton

## What it does

The `cs238-robotaxis` package and its tooling, so every later feature
starts from the same checked foundation: `pyproject.toml` managed by uv
(Python 3.12, pinned dependencies, committed `uv.lock`, CPU PyTorch), the
`src/cs238_robotaxis/` layout, Ruff, basedpyright in strict mode,
jaxtyping with beartype under pytest, the three pytest tiers (default,
`city`, `gpu`), pre-commit, and a GitHub Actions workflow.

## Why

The conventions were accepted on 2026-11-04. Building them first means no
later feature has to retrofit linting, typing or tests.
