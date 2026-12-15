"""flowkit import: writes flow.py, --strict, --stdout, and an import -> build -> diff round trip."""

from __future__ import annotations

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from flowkit.cli import main
from tests.helpers import EXAMPLES, home_settings, load_example

DESIGNER = EXAMPLES / "designer" / "mixed-hand-written.json"


def run(*argv: str) -> tuple[int, str]:
    """Runs main(argv) and returns the exit code with what it printed."""
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = main(list(argv))
    return code, out.getvalue()


class ImportCommandTest(unittest.TestCase):
    """The import command in a temporary project."""

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.flows = self.root / "flows"
        self.flows.mkdir()
        (self.flows / "solution.json").write_text(json.dumps(home_settings()), encoding="utf-8")

    def test_import_writes_a_flow_that_checks_builds_and_has_no_drift(self) -> None:
        code, out = run("import", str(DESIGNER), "--name", "Mixed orders", "--flows-dir", str(self.flows))
        self.assertEqual(code, 0, out)
        self.assertIn("unmapped", out)
        self.assertTrue((self.flows / "mixed-orders" / "flow.py").exists())
        self.assertEqual(run("check", str(self.flows))[0], 0)
        self.assertEqual(run("build", "--flows-dir", str(self.flows))[0], 0)
        built = self.flows / "out" / "MixedOrders" / "flow.json"
        code, out = run("diff", str(built), "--flows-dir", str(self.flows))
        self.assertEqual(code, 0, out)
        code, out = run("diff", str(DESIGNER), "--flows-dir", str(self.flows))
        self.assertEqual(code, 0, out)

    def test_strict_fails_and_writes_nothing(self) -> None:
        code, _ = run("import", str(DESIGNER), "--strict", "--flows-dir", str(self.flows))
        self.assertEqual(code, 1)
        self.assertEqual(list(self.flows.glob("*/flow.py")), [])

    def test_strict_passes_when_everything_maps(self) -> None:
        exported = self.root / "stale-visits" / "flow.json"
        exported.parent.mkdir()
        exported.write_text(json.dumps(load_example("stale-visits").to_json("test")), encoding="utf-8")
        code, out = run("import", str(exported), "--strict", "--flows-dir", str(self.flows))
        self.assertEqual(code, 0, out)
        self.assertTrue((self.flows / "stale-visits" / "flow.py").exists())

    def test_refuses_to_overwrite_without_force(self) -> None:
        args = ("import", str(DESIGNER), "--name", "Same", "--flows-dir", str(self.flows))
        self.assertEqual(run(*args)[0], 0)
        self.assertEqual(run(*args)[0], 1)
        self.assertEqual(run(*args, "--force")[0], 0)

    def test_stdout_prints_and_writes_nothing(self) -> None:
        code, out = run("import", str(DESIGNER), "--stdout", "--flows-dir", str(self.flows))
        self.assertEqual(code, 0)
        self.assertIn("flow = Flow(", out)
        self.assertEqual(list(self.flows.glob("*/flow.py")), [])
