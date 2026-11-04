# Project skeleton: status

**Complete (2026-11-04, commit `09673e0`).** No run keys: this feature
produces no results.

## Log

- 2026-11-04: planned with the author.
- 2026-11-04: built. Checked locally, by running each check:
  - `uv lock` resolves 60 packages; `uv sync` installs them; PyTorch is
    the CPU build (`2.15.0+cpu`).
  - Ruff (lint and format) and basedpyright (strict) report no errors.
  - `uv run pytest` passes 3 tests. With the jaxtyping hook switched off
    (`-o addopts=""`), the two shape and dtype tests **fail**, so the
    shape checking is live, not just configured.
  - `-m city` and `-m gpu` select no tests (empty tiers for now).
  - pre-commit (Ruff, Gitleaks) and pre-push (basedpyright, pytest) hooks
    pass on all files. Gitleaks **blocks** a fake Hugging Face token in a
    throwaway clone.
  - The CI Gitleaks step, rehearsed locally: checksum verified, 41 commits
    scanned, no leaks.
- 2026-11-04: first CI run on `main`
  ([run 41910237893](https://github.com/nicbk/cs238-robotaxis/actions/runs/41910237893))
  passed every step in 42 s: locked install, Ruff lint and format,
  basedpyright, pytest default tier, and the Gitleaks history scan.
  All acceptance criteria are met.
