"""Snapshots of what a build writes (zip entry names and flow.json), to catch accidental output drift.

Change the output on purpose? Run with UPDATE_SNAPSHOTS=1 to rewrite tests/snapshots/, then review the diff.
"""

from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path

from tests.helpers import load_example, read_zip, solution

SNAPSHOTS = Path(__file__).resolve().parent / "snapshots"


def expect(name: str, actual: str) -> str:
    """The stored snapshot `name`, after rewriting it from `actual` when UPDATE_SNAPSHOTS is set."""
    path = SNAPSHOTS / name
    if os.environ.get("UPDATE_SNAPSHOTS"):
        path.write_text(actual, encoding="utf-8", newline="\n")
    return path.read_text(encoding="utf-8")


class SnapshotTest(unittest.TestCase):
    """The two example flows, built into a solution."""

    def test_zip_entries_and_flow_json(self) -> None:
        for folder in ("stale-visits", "overdue-tasks"):
            with self.subTest(flow=folder), tempfile.TemporaryDirectory() as tmp:
                flow = load_example(folder)
                home = solution(flow)
                entries = read_zip(home.build(Path(tmp)))
                names = "\n".join(sorted(n.replace(flow.id(home).upper(), "<WORKFLOW-ID>") for n in entries)) + "\n"
                self.assertEqual(names, expect(f"{folder}.entries.txt", names))
                text = json.dumps(flow.to_json(home.flow_prefix), indent=2) + "\n"
                self.assertEqual(text, expect(f"{folder}.flow.json", text))
