"""flowkit import: turn an exported flow (flow.json, definition or solution zip) into flows/<name>/flow.py."""

from __future__ import annotations

import argparse
import re
from collections import Counter
from pathlib import Path

from ..importer import read_flow, render_flow
from ..importer.render import folder_name


def add_arguments(parser: argparse.ArgumentParser) -> None:
    """The exported file and the options that name the flow and choose where it is written."""
    parser.add_argument("source", type=Path, help="exported flow.json, bare definition or solution zip")
    parser.add_argument("--name", default=None, help="display name of the flow (default: from the file)")
    parser.add_argument("--key", default=None, help="PascalCase key (default: from the name)")
    parser.add_argument("--folder", default=None, help="flow folder name (default: from the key)")
    parser.add_argument("--flows-dir", type=Path, default=Path("flows"), help="folder of <name>/flow.py")
    parser.add_argument("--workflow", default=None, help="part of the workflow file name, for a zip with several")
    parser.add_argument("--stdout", action="store_true", help="print the flow.py instead of writing it")
    parser.add_argument("--force", action="store_true", help="overwrite an existing flow.py")
    parser.add_argument("--strict", action="store_true", help="fail, and write nothing, if anything is unmapped")


def run(args: argparse.Namespace) -> int:
    """Writes the flow.py and prints a summary of what was left as raw dicts; 1 on errors or with --strict."""
    try:
        imported = read_flow(args.source, args.workflow)
    except (ValueError, OSError) as error:  # json.JSONDecodeError is a ValueError
        print(f"error: {error}")
        return 1
    words = re.sub(r"[^A-Za-z0-9]+", " ", args.name or imported.name_hint).split() or ["Imported"]
    name = args.name or " ".join(words)
    key = args.key or "".join(w[:1].upper() + w[1:] for w in words)
    rendered = render_flow(imported.definition, key, name, imported.connection_references)
    if rendered.unmapped:
        counts = Counter(re.sub(r".*\((.*)\)$", r"\1", item) for item in rendered.unmapped)
        summary = ", ".join(f"{kind} x{count}" for kind, count in sorted(counts.items()))
        print(f"{len(rendered.unmapped)} unmapped, kept as raw dicts: {summary}")
        if args.strict:
            print("error: --strict: nothing written.")
            return 1
    if args.stdout:
        print(rendered.text, end="")
        return 0
    target: Path = args.flows_dir / (args.folder or folder_name(key)) / "flow.py"
    if target.exists() and not args.force:
        print(f"error: {target} already exists (use --force).")
        return 1
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(rendered.text, encoding="utf-8")
    print(f"Wrote {target}. It is a starting point: review it, then run flowkit check.")
    return 0
