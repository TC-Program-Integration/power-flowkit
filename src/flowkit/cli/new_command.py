"""flowkit new <name>: scaffold a flow folder, and flows/solution.json when the project has none."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

FLOW_TEMPLATE = '''"""{title}."""

from flowkit import Flow, chain, compose, manual_trigger

flow = Flow(
    name="{title}",
    key="{key}",
    description="",
    trigger=manual_trigger(),
    actions=chain({{"Say_hello": compose("Hello from {title}")}}),
)
'''

SOLUTION_TEMPLATE = {
    "uniqueName": "MyFlows",
    "displayName": "My flows",
    "publisher": "mypublisher",
    "prefix": "myorg",
    "optionPrefix": 10000,
    "version": "1.0.0.0",
}


def add_arguments(parser: argparse.ArgumentParser) -> None:
    """The flow folder name (letters, digits, - and _) and --flows-dir (default flows)."""
    parser.add_argument("name", help="folder name of the new flow, e.g. overdue-tasks")
    parser.add_argument("--flows-dir", type=Path, default=Path("flows"), help="folder of <name>/flow.py")


def run(args: argparse.Namespace) -> int:
    """Creates <flows-dir>/<name>/flow.py; refuses to overwrite one. Returns 1 on a bad name or existing flow."""
    name: str = args.name
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]*", name):
        print(f'error: "{name}" is not a usable folder name (letters, digits, - and _; start with a letter).')
        return 1
    target = args.flows_dir / name / "flow.py"
    if target.exists():
        print(f"error: {target} already exists.")
        return 1
    words = re.split(r"[-_]+", name)
    key = "".join(w[:1].upper() + w[1:] for w in words)
    title = " ".join(words).capitalize()
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(FLOW_TEMPLATE.format(title=title, key=key), encoding="utf-8")
    print(f"Created {target}")
    settings = args.flows_dir / "solution.json"
    if not settings.exists():
        settings.write_text(json.dumps(SOLUTION_TEMPLATE, indent=2) + "\n", encoding="utf-8")
        print(f"Created {settings}: set your publisher and prefix.")
    return 0
