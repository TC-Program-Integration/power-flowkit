# power-flowkit

[![PyPI version](https://img.shields.io/pypi/v/power-flowkit.svg)](https://pypi.org/project/power-flowkit/)
[![Python >=3.10](https://img.shields.io/pypi/pyversions/power-flowkit.svg)](https://pypi.org/project/power-flowkit/)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![CI](https://github.com/TC-Program-Integration/power-flowkit/actions/workflows/ci.yml/badge.svg)](https://github.com/TC-Program-Integration/power-flowkit/actions/workflows/ci.yml)

Write **Power Automate cloud flows** as Python, check them offline before touching Dataverse, and package them as importable unmanaged **Dataverse solution `.zip` files**.

- **Import name**: `flowkit` (includes `py.typed` strict typing marker)
- **Zero runtime dependencies**: Python standard library only (`>=3.10`)
- **Offline static checking**: `check()` catches broken `@outputs(...)` / `@variables(...)` / `runAfter` references, invalid `empty()` usage on choices/integers, and malformed expressions before deployment
- **Deterministic packaging**: `Solution.build()` writes `flow.json`, `flows.json`, and an unmanaged Dataverse solution `.zip` importable via `make.powerapps.com`, `pac solution import`, or [Flows as Code](https://github.com/TC-Program-Integration/FlowsAsCode)

## Two ways to adopt

- **Standalone in any Python project (PyPI)**: Run `uv add power-flowkit` (or `pip install power-flowkit`), write your flow modules, and build solution `.zip` files you can import into any Power Platform environment. See [`examples/minimal-flow/`](examples/minimal-flow/).
- **Turnkey project template**: Use [`TC-Program-Integration/Power-Platform-Starter`](https://github.com/TC-Program-Integration/Power-Platform-Starter) if you also want TypeScript/React web resources, Schema as Code, and pre-wired `pnpm flows:build` automation.

## Quick start

```bash
uv add power-flowkit
# or
pip install power-flowkit
```

```python
from pathlib import Path
from flowkit import Flow, Solution, chain, dataverse, recurrence

flow = Flow(
    name="Close stale site visits",
    key="StaleVisits",
    trigger=recurrence("Day", 1, hours=[6]),
    actions=chain(
        {
            "List_stale_visits": dataverse(
                "ListRecords",
                {"entityName": "contoso_visits", "$filter": "statecode eq 0"},
            ),
        }
    ),
)

Solution(
    unique_name="ContosoFlows",
    display_name="Contoso Flows",
    publisher="contosopublisher",
    prefix="contoso",
    option_prefix=12345,
    flows=[flow],
).build(Path("out"))
```

## Command line

```bash
flowkit new overdue-tasks            # scaffold flows/overdue-tasks/flow.py and flows/solution.json
flowkit check [--schema schema.json] # offline checks, including literal secrets in Http actions
flowkit build [--only SOLUTION]      # flow.json files and one solution zip per solution in flows/out/
flowkit diff deployed.json --flow overdue-tasks   # drift between the code and an exported flow or zip
flowkit import export.zip --workflow Overdue      # designer export -> flows/<name>/flow.py
```

`flowkit import` is a best-effort starting point: it uses the library's helpers wherever they rebuild the action
exactly and keeps everything else as a raw dict marked `# unmapped: <type>`. Use `--strict` in CI to fail when
anything is unmapped. `--schema` takes an optional JSON snapshot of your Dataverse tables, for example
`{"entities": {"contoso_tasks": {"columns": ["contoso_name"], "choices": {"contoso_status": [1, 2]}}}}`.

Examples: `examples/minimal-flow`, `error-handling`, `parallel-branches` and `secure-http`.
## Documentation

Official documentation (English & Français): **https://tc-program-integration.github.io/docs/tools/libraries/power-flowkit/**

- [Overview & comparison](https://tc-program-integration.github.io/docs/tools/libraries/power-flowkit/)
- [Install & quickstart](https://tc-program-integration.github.io/docs/tools/libraries/power-flowkit/getting-started/)
- [Cookbook & real-world patterns](https://tc-program-integration.github.io/docs/tools/libraries/power-flowkit/cookbook/)
- [Flows & triggers](https://tc-program-integration.github.io/docs/tools/libraries/power-flowkit/flows-and-triggers/)
- [Actions, control flow & options](https://tc-program-integration.github.io/docs/tools/libraries/power-flowkit/actions-and-control/)
- [Connectors & choice lookups](https://tc-program-integration.github.io/docs/tools/libraries/power-flowkit/connectors-and-choices/)
- [Environment variables](https://tc-program-integration.github.io/docs/tools/libraries/power-flowkit/environment-variables/)
- [Expressions & static checker](https://tc-program-integration.github.io/docs/tools/libraries/power-flowkit/expressions-and-checks/)
- [Building, multi-solution & links](https://tc-program-integration.github.io/docs/tools/libraries/power-flowkit/building-and-packaging/)
- [FAQ & troubleshooting](https://tc-program-integration.github.io/docs/tools/libraries/power-flowkit/faq-and-troubleshooting/)
- [Module layout & contributing](https://tc-program-integration.github.io/docs/tools/libraries/power-flowkit/contributing/)
- [En français : Documentation officielle](https://tc-program-integration.github.io/docs/fr/tools/libraries/power-flowkit/)

Companion TypeScript / React / Schema DSL package: [`@tc-program-integration/power-kit`](https://github.com/TC-Program-Integration/power-kit).

## Developing `power-flowkit`

Needs [uv](https://docs.astral.sh/uv/) and Python 3.10+:

```bash
uv sync
uv run black --check .
uv run ruff check .
uv run pyright
uv run python -m unittest discover -s tests -t . -p "test_*.py"
```

The library source lives in `src/flowkit/` (solution XML templates in `src/flowkit/templates/`), tests live in `tests/`, and example workflows live in `tests/fixtures/` and `examples/`. See [CONTRIBUTING.md](CONTRIBUTING.md).

See [CHANGELOG.md](CHANGELOG.md) for what changed in each release.

## Maintainer release checklist

```bash
uv version --bump patch            # or minor: updates pyproject.toml and uv.lock; move the CHANGELOG entries under the new version
git commit -am "X.Y.Z"             # X.Y.Z is the new version
git tag -a vX.Y.Z -m X.Y.Z
git push --follow-tags             # CI checks, then publishes to PyPI via OIDC trusted publishing
```

## History

This package was extracted from [`TC-Program-Integration/Power-Platform-Starter`](https://github.com/TC-Program-Integration/Power-Platform-Starter) via [`TC-Program-Integration/power-kit`](https://github.com/TC-Program-Integration/power-kit) (`v2.4.0`–`v2.5.0`) and became standalone at `v2.5.0`.

## License

MIT. See [LICENSE](LICENSE).
