"""flowkit diff: a flow.json and a solution zip, identical and drifted."""

from __future__ import annotations

import contextlib
import io
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from flowkit.cli import main
from tests.helpers import EXAMPLES, home_settings


def run(*argv: str) -> tuple[int, str]:
    """Runs main(argv) and returns the exit code with what it printed."""
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = main(list(argv))
    return code, out.getvalue()


class DiffCommandTest(unittest.TestCase):
    """The diff command against what `flowkit build` wrote."""

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.flows = Path(tmp.name) / "flows"
        self.flows.mkdir()
        for name in ("stale-visits", "overdue-tasks"):
            shutil.copytree(EXAMPLES / name, self.flows / name, ignore=shutil.ignore_patterns("__pycache__"))
        (self.flows / "solution.json").write_text(json.dumps(home_settings()), encoding="utf-8")
        self.assertEqual(run("build", "--flows-dir", str(self.flows))[0], 0)
        self.out = self.flows / "out"

    def diff(self, deployed: Path, *extra: str) -> tuple[int, str]:
        return run("diff", str(deployed), "--flows-dir", str(self.flows), "--flow", "stale-visits", *extra)

    def test_flow_json_matches(self) -> None:
        self.assertEqual(self.diff(self.out / "StaleVisits" / "flow.json")[0], 0)

    def test_zip_matches_among_several_workflows(self) -> None:
        zips = [p for p in self.out.iterdir() if p.suffix == ".zip"]
        self.assertEqual(self.diff(zips[0])[0], 0)

    def test_drift_exits_1_and_json_format(self) -> None:
        path = self.out / "StaleVisits" / "flow.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data["properties"]["definition"]["actions"]["Surprise"] = {"type": "Compose", "inputs": 1}
        path.write_text(json.dumps(data), encoding="utf-8")
        code, text = self.diff(path, "--format", "json")
        self.assertEqual(code, 1)
        self.assertIn("actions.Surprise: added", json.loads(text)["differences"])

    def test_needs_flow_when_several(self) -> None:
        code, text = run("diff", str(self.out / "StaleVisits" / "flow.json"), "--flows-dir", str(self.flows))
        self.assertEqual(code, 1)
        self.assertIn("--flow", text)
