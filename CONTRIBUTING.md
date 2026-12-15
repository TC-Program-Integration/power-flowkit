# Contributing to `power-flowkit`

Contributions from external developers and teams are welcome.

## Development workflow

1. Fork or branch from `main` (for example `feat/connector-helper` or `fix/check-rule`).
2. Sync the editable package and dev dependencies with `uv`:
   ```bash
   uv sync
   ```
3. Add or update modules in `src/flowkit/` alongside tests in `tests/` (`actions/`, `build/`, `check/`, `connectors/`, `triggers/`).
4. Run all quality checks before opening a pull request:
   ```bash
   uv run black --check .
   uv run ruff check .
   uv run pyright
   uv run python -m unittest discover -s tests -t . -p "test_*.py"
   uv run python scripts/check_file_size.py
   ```
5. Open a pull request into `main`. CI runs Black, Ruff, Pyright, unit tests, and `uv build`.

## Code & module conventions

- **Zero runtime dependencies**: `src/flowkit/` must use only the Python 3.10+ standard library (`dependencies = []`).
- **Acyclic module structure**: Keep dependencies flowing cleanly (`types.py` → `connectors/` & `triggers/` → `actions/` → `check/` (`functions.py`, `rules.py`) → `build/` → `cli/`).
- **Docstrings**: Every module, class, function, and method must have a PEP 257 docstring (`ruff` enforces `D` rules).
- **File size**: Keep source files compact (**175 lines or fewer**) by splitting focused helpers into separate modules.
- **No tenant-specific data**: Never commit tenant URLs, publisher names, GUIDs, tokens, or emails.

See the [Module layout & contributing guide](https://tc-program-integration.github.io/docs/tools/libraries/power-flowkit/contributing/) for architectural details.
