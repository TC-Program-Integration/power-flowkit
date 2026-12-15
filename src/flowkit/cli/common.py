"""Shared pieces of the commands: the Command record and finding flow files."""

from __future__ import annotations

import argparse
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Command:
    """One subcommand: its name, help text, how it adds arguments and how it runs (returning the exit code)."""

    name: str
    help: str
    add_arguments: Callable[[argparse.ArgumentParser], None]
    run: Callable[[argparse.Namespace], int]


def flow_files(path: Path) -> list[Path]:
    """The flow.py files `path` stands for: the file itself, <path>/flow.py, or every <path>/*/flow.py (sorted)."""
    if path.is_file():
        return [path]
    if (path / "flow.py").is_file():
        return [path / "flow.py"]
    return sorted(path.glob("*/flow.py"))
