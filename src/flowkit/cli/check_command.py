"""flowkit check: load flows and print what check() finds."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from ..build import load_flow
from ..check import check
from ..types import Json
from .common import flow_files


def add_arguments(parser: argparse.ArgumentParser) -> None:
    """Optional paths: a flows folder, a flow folder or flow.py files (default: ./flows)."""
    parser.add_argument("--schema", type=Path, default=None, help="JSON snapshot of Dataverse tables and columns")
    parser.add_argument("paths", nargs="*", type=Path, default=[Path("flows")], help="flows dir, flow dir or flow.py")


def run(args: argparse.Namespace) -> int:
    """Prints "<flow>: <problem>" lines; returns 1 if any flow has a problem or none is found, else 0."""
    schema: dict[str, Json] | None = None
    if args.schema is not None:
        try:
            schema = json.loads(args.schema.read_text(encoding="utf-8"))
        except (OSError, ValueError) as error:
            print(f"error: cannot read the schema snapshot: {error}")
            return 1
    files = [file for path in args.paths for file in flow_files(path)]
    if not files:
        print("No flow.py found.")
        return 1
    failed = False
    for file in files:
        try:
            flow = load_flow(file)
        except (ValueError, ImportError) as error:
            print(f"{file}: {error}")
            failed = True
            continue
        found = check(flow.definition(), schema)
        failed = failed or bool(found)
        for problem in found:
            print(f"{flow.name}: {problem}")
    if not failed:
        print(f"{len(files)} flow(s) checked: no problems.")
    return 1 if failed else 0
