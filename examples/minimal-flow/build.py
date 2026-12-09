"""Builds the minimal example flow into flow.json and an unmanaged Dataverse solution zip."""

from __future__ import annotations

import importlib.util
from pathlib import Path
from typing import cast

from flowkit import Flow, Solution


def load_example_flow(path: Path) -> Flow:
    """Loads the `flow` object exported by `flow.py`."""
    spec = importlib.util.spec_from_file_location("example_flow", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Could not load flow module at {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return cast(Flow, module.flow)


def main() -> None:
    """Validates the example flow and writes build outputs next to this script."""
    here = Path(__file__).resolve().parent
    flow = load_example_flow(here / "flow.py")
    solution = Solution(
        unique_name="ContosoTasks",
        display_name="Contoso Tasks",
        display_name_fr="Tâches Contoso",
        publisher="contosopublisher",
        prefix="contoso",
        option_prefix=12345,
        version="1.0.0.0",
        flows=[flow],
    )
    zip_path = solution.build(here / "out")
    print(f"Built {zip_path}")


if __name__ == "__main__":
    main()
