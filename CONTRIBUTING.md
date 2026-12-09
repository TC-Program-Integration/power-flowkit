# Contributing

A change to flowkit always takes the same road, even when only one project needs it today:

1. **Here**: change or add the helper in `src/flowkit/`, with a test in the matching folder of `tests/`
   (`actions/`, `build/`, `check/`, `connectors/`, `triggers/`). Every check must pass (see the README). Open a pull
   request; CI runs the same checks.
2. **Release**: once merged, `uv version --bump patch` (a fix) or `minor` (an addition), commit, `git tag -a v<version> -m <version>`,
   `git push --follow-tags`. GitHub publishes to PyPI.
3. **The starter**: raise `power-flowkit==x.y.z` in its `pyproject.toml`, and add a row to the guide's flowkit
   reference.
4. **A project**: `pnpm kit:update`, then `uv sync`; then use the change.

Never copy flowkit into a project (`flows/lib/flowkit`) or point a project at a path or git source: the projects'
`flowkit-boundary` test fails on both.

## Rules

- Every module, class, function and method has a docstring.
- No file is longer than 175 lines: split it into modules.
- Only the standard library.
- Nothing environment-specific: this repository is public. No environment addresses, ids, names, emails or keys.

- Module layout & contributing guide: https://tc-program-integration.github.io/docs/tools/libraries/power-flowkit/contributing/
- Shared coding rules: https://tc-program-integration.github.io/docs/guide/8-reference/project/conventions/
