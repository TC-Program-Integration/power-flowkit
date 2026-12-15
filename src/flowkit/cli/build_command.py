"""flowkit build: check every flow, then write flow.json files, flows.json and one zip per solution."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from ..build import Flow, load_flow, load_settings, solutions_for, write_project
from ..check import FlowCheckError
from .common import flow_files


def add_arguments(parser: argparse.ArgumentParser) -> None:
    """--flows-dir (default flows), --out (default <flows-dir>/out) and --only SOLUTION."""
    parser.add_argument("--flows-dir", type=Path, default=Path("flows"), help="folder of <name>/flow.py")
    parser.add_argument("--out", type=Path, default=None, help="output folder (default: <flows-dir>/out)")
    parser.add_argument("--only", default=None, help="unique name of the one solution to write")


def run(args: argparse.Namespace) -> int:
    """Builds the project; prints the zips written, or the plain message and returns 1 when it cannot."""
    flows_dir: Path = args.flows_dir
    try:
        files = flow_files(flows_dir)
        if not files:
            raise ValueError(f"No flows/<name>/flow.py found in {flows_dir}.")
        flows: dict[str, Flow] = {file.parent.name: load_flow(file) for file in files}
        settings = load_settings(flows_dir / "solution.json")
        solutions, warnings = solutions_for(settings, flows, list(flows))
        for warning in warnings:
            print(f"warning: {warning}")
        written = write_project(solutions, args.out or flows_dir / "out", args.only)
    except FlowCheckError as error:
        print(error)
        return 1
    except (ValueError, OSError, ImportError, json.JSONDecodeError) as error:
        print(f"error: {error}")
        return 1
    for solution, zip_path in written:
        print(f"{solution.unique_name}: {zip_path}")
    return 0
