# Coding conventions

Python tooling, style, typing, and repository layout. Status: **accepted by the author (2026-11-04: "conventions make sense so far").** PyTorch is
decided (author, 2026-11-03). Versions checked on PyPI on 2026-11-03.

## Conventions

1. **Python 3.12.** It is Colab's default runtime Python
   ([Colab Enterprise runtimes](https://docs.cloud.google.com/colab/docs/runtimes);
   the consumer Colab version is to be confirmed on a free runtime). NumPy
   2.5 needs at least 3.12.
2. **uv** (0.13.7) manages the environment, with a committed `uv.lock`. CUDA
   builds of PyTorch come from PyTorch's own package index, configured in
   `[tool.uv.sources]`. The CPU build is used everywhere else.
3. **`src/` layout:** one package (name to be chosen), with tests in
   `tests/`. Modules follow the AGENTS.md rule that each concern is its own
   module: road network, signals, demand, the queue simulator, policies,
   search, training, evaluation, plotting.
4. **Pinned core dependencies** (current on 2026-11-03): `torch` 2.15.0,
   `numpy` 2.5.4, `scipy` 1.18.1, `pandas` 3.1.0, `pyarrow` 26.0.1,
   `matplotlib` 3.11.2, and `osmnx` 2.1.1. OSMnx is only used for the
   one-time network build.
5. **Ruff** (0.17.3) is the single formatter and linter, with the rule
   groups `E, F, I, UP, B, SIM, C4, PERF, RUF, NPY, PT, D` and Google-style
   docstrings.
6. **basedpyright** (1.40.2) in strict mode.
7. **Tensor shapes and dtypes** are annotated with
   [jaxtyping](https://pypi.org/project/jaxtyping/) (0.3.11) at function
   boundaries, for example `queue_len: Int[Tensor, "segments"]`. They are
   checked at runtime by beartype (0.23.1) only under pytest, never in paid
   runs. This makes AGENTS.md's "document tensor shapes" checkable.
8. **pre-commit** (4.7.0): Ruff and Gitleaks on commit; the type check and
   the default test tier before push.
9. **Comments say why, not what.** Every module and public function has a
   docstring giving its behaviour, units, and shapes. There is no
   commented-out code.

## Decided by the author (2026-11-04)

- **Package name `cs238-robotaxis`**, the same as the GitHub repository.
  Python import names cannot contain hyphens, so the import name is
  `cs238_robotaxis` (agent's reading, standard practice): `src/cs238_robotaxis/`.

## Implemented (2026-11-04)

Built in [../../features/project-skeleton/](../../features/project-skeleton/status.md):
`pyproject.toml`, `uv.lock`, `.pre-commit-config.yaml`, and
`.github/workflows/ci.yml`. How to run the checks is in
[../../README.md](../../README.md).

Choices made while building it, **awaiting the author's review** (nobody
decided them):
- Ruff skips `research/` and `other-project/`. Evidence scripts are frozen
  records of how a measurement was made, so they are not reformatted.
- Gitleaks scans staged changes on commit, and the whole history in CI.
- Ruff runs at commit time only; basedpyright and the default test tier
  before push.
- CI uses `ubuntu-24.04` with a 20-minute limit.
- uv was upgraded in this session from 0.11.32 to the pinned 0.13.7.
