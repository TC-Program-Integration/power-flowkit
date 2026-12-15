"""flowkit diff: compare a built flow with an exported flow.json or solution zip."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from ..build import Flow, Solution, load_flow, load_settings, solutions_for
from ..build.deployed import read_deployed
from ..build.diff import diff_definitions
from .common import flow_files


def add_arguments(parser: argparse.ArgumentParser) -> None:
    """The deployed file, --flows-dir (default flows), --flow FOLDER and --format text|json."""
    parser.add_argument("deployed", type=Path, help="exported flow.json, bare definition or solution zip")
    parser.add_argument("--flows-dir", type=Path, default=Path("flows"), help="folder of <name>/flow.py")
    parser.add_argument("--flow", default=None, help="folder name of the flow to compare (needed with several flows)")
    parser.add_argument("--format", choices=["text", "json"], default="text", help="output format")


def run(args: argparse.Namespace) -> int:
    """Prints the differences; returns 0 when identical, 1 on drift or when the comparison cannot be made."""
    try:
        home, flow = _built_flow(args.flows_dir, args.flow)
        deployed = read_deployed(args.deployed, flow.name, flow.id(home))
    except (ValueError, OSError, ImportError) as error:  # json.JSONDecodeError is a ValueError
        print(f"error: {error}")
        return 1
    differences = diff_definitions(flow.definition(), deployed)
    if args.format == "json":
        print(json.dumps({"flow": flow.key, "identical": not differences, "differences": differences}, indent=2))
    elif differences:
        print(f"{flow.name} differs from {args.deployed}:")
        print("\n".join(f"  {line}" for line in differences))
    else:
        print(f"{flow.name} matches {args.deployed}.")
    return 1 if differences else 0


def _built_flow(flows_dir: Path, folder: str | None) -> tuple[Solution, Flow]:
    """The home solution (for the workflow id) and the flow of `folder`, or of the only flow. Raises ValueError."""
    files = flow_files(flows_dir)
    if folder is not None:
        files = [f for f in files if f.parent.name == folder]
    if len(files) != 1:
        raise ValueError(
            f"Expected one flow in {flows_dir}, found {len(files)}: use --flow FOLDER."
            if folder is None
            else f'No flow folder "{folder}" in {flows_dir}.'
        )
    flows = {files[0].parent.name: load_flow(files[0])}
    settings = load_settings(flows_dir / "solution.json")
    solutions, _ = solutions_for(settings, flows, list(flows))
    return solutions[0], flows[files[0].parent.name]
