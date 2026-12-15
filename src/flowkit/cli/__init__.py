"""The `flowkit` command line. Each command is one entry of COMMANDS: add one line to add a command."""

from __future__ import annotations

import argparse
from collections.abc import Sequence

from . import build_command, check_command, diff_command, import_command, new_command
from .common import Command

COMMANDS: list[Command] = [
    Command("check", "Check flows offline and print their problems.", check_command.add_arguments, check_command.run),
    Command(
        "build",
        "Check flows and write flow.json files and solution zips.",
        build_command.add_arguments,
        build_command.run,
    ),
    Command(
        "diff",
        "Compare a built flow with an exported flow.json or solution zip.",
        diff_command.add_arguments,
        diff_command.run,
    ),
    Command(
        "import",
        "Turn an exported flow (flow.json or solution zip) into flows/<name>/flow.py.",
        import_command.add_arguments,
        import_command.run,
    ),
    Command(
        "new",
        "Create flows/<name>/flow.py (and flows/solution.json if missing).",
        new_command.add_arguments,
        new_command.run,
    ),
]


def build_parser() -> argparse.ArgumentParser:
    """The argument parser with one subcommand per entry of COMMANDS."""
    parser = argparse.ArgumentParser(prog="flowkit", description="Write, check and package Power Automate flows.")
    subparsers = parser.add_subparsers(dest="command", required=True)
    for command in COMMANDS:
        sub = subparsers.add_parser(command.name, help=command.help)
        command.add_arguments(sub)
        sub.set_defaults(run=command.run)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Runs the command named in `argv` (default: sys.argv) and returns its exit code: 0 ok, 1 problems, 2 usage."""
    args = build_parser().parse_args(argv)
    return int(args.run(args))
