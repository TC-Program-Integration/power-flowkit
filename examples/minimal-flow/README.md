# Minimal Standalone Flow Example

Build a checked Power Automate flow and unmanaged Dataverse solution `.zip` without cloning any starter repository.

## Run

```bash
uv pip install power-flowkit   # or from repo root: uv run python examples/minimal-flow/build.py
uv run python examples/minimal-flow/build.py
```

Outputs are written to `examples/minimal-flow/out/`:

- `out/OverdueTasks/flow.json` — Power Automate workflow JSON
- `out/flows.json` — machine-readable index with deterministic `workflowId`
- `out/ContosoTasks_1_0_0_0.zip` — unmanaged Dataverse solution ready for `make.powerapps.com` or `pac solution import`

## With the `flowkit` command line

`build.py` shows the library API. The same project can use the CLI, which follows the `flows/<name>/flow.py` layout:

```bash
flowkit new overdue-tasks      # creates flows/overdue-tasks/flow.py and flows/solution.json
flowkit check                  # offline checks for every flow
flowkit build                  # flow.json files and one zip per solution in flows/out/
flowkit diff flows/out/OverdueTasks/flow.json deployed.json   # compare with an exported flow
```

To start from a flow built in the designer, export it and run `flowkit import export.zip` (or `flowkit import flow.json`): it writes `flows/<name>/flow.py`. Import is a best-effort starting point; read the `# unmapped:` comments, then run `flowkit check`. Use `--strict` in CI to fail when anything could not be mapped.
