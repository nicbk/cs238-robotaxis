# Project skeleton: acceptance criteria

Checked by running the feature the way it will be used (AGENTS.md,
"Verify against intent, by running it").

- `uv sync` builds the environment from `uv.lock` in a fresh checkout.
- `uv run ruff check`, `uv run ruff format --check` and
  `uv run basedpyright` report no errors.
- `uv run pytest` runs the default tier and passes. It includes one test
  that a jaxtyping shape annotation **fails** on a wrong shape under
  pytest, so the shape checking is shown to be live, not just configured.
- `uv run pytest -m city` and `-m gpu` select only their tiers (empty
  for now, reported as such).
- The CI workflow runs the same checks on a push and passes, with Actions
  pinned by commit SHA and a read-only token.
- `.env` stays ignored; Gitleaks runs in pre-commit and CI.
