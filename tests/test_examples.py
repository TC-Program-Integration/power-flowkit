"""Every example under examples/ loads, passes check() and builds into a solution zip, so none can rot."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from flowkit import Solution, check, load_flow
from tests.helpers import read_zip

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"


class ExamplesTest(unittest.TestCase):
    """One subtest per example folder."""

    def test_every_example_checks_and_builds(self) -> None:
        folders = sorted(p.parent for p in EXAMPLES.glob("*/flow.py"))
        self.assertGreaterEqual(len(folders), 4)
        for folder in folders:
            with self.subTest(example=folder.name), tempfile.TemporaryDirectory() as tmp:
                flow = load_flow(folder / "flow.py")
                self.assertEqual(check(flow.definition()), [])
                names = read_zip(
                    Solution(
                        unique_name="Examples",
                        display_name="Examples",
                        publisher="contosopublisher",
                        prefix="contoso",
                        option_prefix=12345,
                        flows=[flow],
                    ).build(Path(tmp))
                ).keys()
                self.assertIn("solution.xml", names)
