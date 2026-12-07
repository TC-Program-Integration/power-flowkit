"""load_flow(): imports flows/<name>/flow.py and returns its flow."""

from __future__ import annotations

import importlib
import sys
import types
from pathlib import Path

from .flow import Flow


def load_flow(file: Path) -> Flow:
    """
    Imports a flows/<name>/flow.py and returns its `flow`. Raises ValueError when it defines none.

    The flow's folder is loaded as a package, so flow.py can be split into modules next to it
    and import them relatively (`from .steps.lookups import find_user`, `from .settings import SITE`).
    Two flows can therefore have modules with the same name without clashing.
    """
    package = f"flow_{file.parent.name.replace('-', '_')}"
    for loaded in [name for name in sys.modules if name == package or name.startswith(f"{package}.")]:
        del sys.modules[loaded]  # a fresh load picks up edits and never mixes two flows
    folder = types.ModuleType(package)
    folder.__path__ = [str(file.parent)]
    sys.modules[package] = folder
    module = importlib.import_module(f"{package}.{file.stem}")
    flow = getattr(module, "flow", None)
    if not isinstance(flow, Flow):
        raise ValueError(f"{file} does not define `flow = Flow(...)`.")
    return flow
