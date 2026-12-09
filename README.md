# power-flowkit

Write Power Automate cloud flows as Python, check them, and package them as a Dataverse solution, from the Power
Platform starter.

```python
from flowkit import Flow, chain, dataverse, recurrence

flow = Flow(name="Close stale site visits", key="StaleVisits", trigger=recurrence(...), actions=chain({...}))
```

- A flow is a `flows/<name>/flow.py` that defines `flow = Flow(...)`; `chain()` runs its actions one after the other.
- `check()` finds the mistakes the designer would only show at run time (unknown references, wrong `runAfter`,
  functions that do not exist).
- `write_project()` writes each flow's `flow.json` and one solution zip per solution, ready to import.

It uses only the standard library. Install it with `uv add power-flowkit`; it is imported as `flowkit`.

Projects made from the starter get it with the rest of the kit (`pnpm kit:update`), which pins the starter's
version.

## Documentation

Official documentation: **https://tc-program-integration.github.io/docs/tools/libraries/power-flowkit/**

- [Overview](https://tc-program-integration.github.io/docs/tools/libraries/power-flowkit/)
- [Install & quickstart](https://tc-program-integration.github.io/docs/tools/libraries/power-flowkit/getting-started/)
- [Flows & triggers](https://tc-program-integration.github.io/docs/tools/libraries/power-flowkit/flows-and-triggers/)
- [Actions, control flow & options](https://tc-program-integration.github.io/docs/tools/libraries/power-flowkit/actions-and-control/)
- [Connectors & choice lookups](https://tc-program-integration.github.io/docs/tools/libraries/power-flowkit/connectors-and-choices/)
- [Environment variables](https://tc-program-integration.github.io/docs/tools/libraries/power-flowkit/environment-variables/)
- [Expressions & static checker](https://tc-program-integration.github.io/docs/tools/libraries/power-flowkit/expressions-and-checks/)
- [Building, multi-solution & links](https://tc-program-integration.github.io/docs/tools/libraries/power-flowkit/building-and-packaging/)
- [Module layout & contributing](https://tc-program-integration.github.io/docs/tools/libraries/power-flowkit/contributing/)
- [En français : Documentation officielle](https://tc-program-integration.github.io/docs/fr/tools/libraries/power-flowkit/)

## Work on it

Needs uv.

```powershell
uv sync                                                  # the package (editable) and the dev tools
uv run black --check . ; uv run ruff check . ; uv run pyright
uv run python -m unittest discover -s tests -t . -p "test_*.py"
```

The source is `src/flowkit/` (the solution XML templates in `src/flowkit/templates/`), the tests are in `tests/`
(two example flows in `tests/fixtures/`). See [CONTRIBUTING.md](CONTRIBUTING.md).

## Release

```powershell
uv version --bump patch            # or minor; writes pyproject.toml and uv.lock
git commit -am "2.5.1"             # the new version
git tag -a v2.5.1 -m 2.5.1          # annotated: --follow-tags pushes only annotated tags
git push --follow-tags             # the Publish workflow checks, then publishes to PyPI
```

Publishing uses trusted publishing (no stored token). A published version cannot be changed: a fix is a new version.

## History

This repository starts at version 2.5.0. Earlier history is in the starter's private repository, then in
[power-kit](https://github.com/TC-Program-Integration/power-kit) (2.4.0 to 2.5.0).

## License

MIT. See [LICENSE](LICENSE).
