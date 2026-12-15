"""flowkit CLI: check, build and new against the example fixtures."""

from __future__ import annotations

import contextlib
import io
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from flowkit.cli import main
from tests.helpers import EXAMPLES, home_settings, load_example, read_zip, solution


def run(*argv: str) -> tuple[int, str]:
    """Runs main(argv) and returns the exit code with what it printed."""
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = main(list(argv))
    return code, out.getvalue()


class CliTest(unittest.TestCase):
    """The commands, run in a temporary project."""

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.flows = self.root / "flows"
        self.flows.mkdir()
        for name in ("stale-visits", "overdue-tasks"):
            shutil.copytree(EXAMPLES / name, self.flows / name, ignore=shutil.ignore_patterns("__pycache__"))
        (self.flows / "solution.json").write_text(json.dumps(home_settings()), encoding="utf-8")

    def test_check_passes_on_fixtures(self) -> None:
        code, out = run("check", str(self.flows))
        self.assertEqual((code, "no problems" in out), (0, True))

    def test_check_fails_when_a_flow_has_problems(self) -> None:
        (self.flows / "broken").mkdir()
        (self.flows / "broken" / "flow.py").write_text(
            "from flowkit import Flow, chain, compose, manual_trigger\n"
            "flow = Flow(name='Broken', key='Broken', trigger=manual_trigger(),\n"
            "            actions=chain({'A': compose(\"@{outputs('Missing')}\")}))\n",
            encoding="utf-8",
        )
        code, out = run("check", str(self.flows))
        self.assertEqual(code, 1)
        self.assertIn("Broken:", out)

    def test_build_writes_zip_and_matches_library_flow_json(self) -> None:
        code, _ = run("build", "--flows-dir", str(self.flows))
        self.assertEqual(code, 0)
        out = self.flows / "out"
        expected = load_example("stale-visits").to_json(solution().flow_prefix)
        key = load_example("stale-visits").key
        actual = json.loads((out / key / "flow.json").read_text(encoding="utf-8"))
        self.assertEqual(actual, json.loads(json.dumps(expected)))
        zips = [p for p in out.iterdir() if p.suffix == ".zip"]
        names = read_zip(zips[0]).keys()
        self.assertIn("solution.xml", names)

    def test_build_reports_unknown_only(self) -> None:
        code, out = run("build", "--flows-dir", str(self.flows), "--only", "Nope")
        self.assertEqual(code, 1)
        self.assertIn("Nope", out)

    def test_build_without_flows_fails(self) -> None:
        code, _ = run("build", "--flows-dir", str(self.root / "empty"))
        self.assertEqual(code, 1)

    def test_new_scaffolds_a_flow_that_checks_and_builds(self) -> None:
        project = self.root / "fresh" / "flows"
        code, _ = run("new", "hello-world", "--flows-dir", str(project))
        self.assertEqual(code, 0)
        self.assertTrue((project / "solution.json").exists())
        self.assertEqual(run("check", str(project))[0], 0)
        self.assertEqual(run("build", "--flows-dir", str(project))[0], 0)
        self.assertEqual(run("new", "hello-world", "--flows-dir", str(project))[0], 1)

    def test_new_rejects_a_bad_name(self) -> None:
        self.assertEqual(run("new", "1 bad", "--flows-dir", str(self.flows))[0], 1)
