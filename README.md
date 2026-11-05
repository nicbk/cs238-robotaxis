# CS238 Robotaxis

Robotaxi and human agents in a road-segment queue simulation of San
Francisco, with and without robotaxi-only tunnels. AA228/CS238 final
project by Nicolas Kennedy.

The project documentation starts at [index.md](./index.md); agent
guidelines are in [AGENTS.md](./AGENTS.md).

## How to set up

Requires [uv](https://docs.astral.sh/uv/) 0.13.7 (pinned in
`pyproject.toml`). uv installs Python 3.12 and every pinned dependency
from `uv.lock`:

```bash
uv sync
```

To also install the tools for the one-time road-network build (OSMnx):

```bash
uv sync --group network-build
```

## How to build the road network

The network is built once from pinned inputs and cached under
`data/network/<cache key>/` (about 80 s and 1 GB of memory on 4 CPUs):

```bash
uv run --group network-build python -m cs238_robotaxis.network.build
```

It prints where the network, its build report and a map were written. A
second run returns the cached network.

## How to fit the demand model

Fitted once from pinned SFCTA, CMP and NHTS data and cached under
`data/demand/<cache key>/` (about 2.5 minutes on 4 CPUs):

```bash
uv run --group network-build python -m cs238_robotaxis.demand.build
```

## How to run the checks

The same checks run in CI on every push.

```bash
uv run ruff check
```

```bash
uv run ruff format --check
```

```bash
uv run basedpyright
```

```bash
uv run pytest
```

`uv run pytest` runs the default tier only: CPU, seconds, small networks.
The slower tiers are selected by marker:

```bash
uv run --group network-build pytest -m city
```

```bash
uv run pytest -m gpu
```

Under pytest, tensor shapes and dtypes annotated with jaxtyping are checked
at runtime by beartype. Outside pytest they are not checked, so runs pay no
cost for it.

## How to install the git hooks

```bash
uv run pre-commit install --hook-type pre-commit --hook-type pre-push
```

Ruff and Gitleaks run on every commit; the type check and the default test
tier run before every push.
