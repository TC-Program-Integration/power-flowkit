"""Every name in flowkit.__all__ resolves, and the export lists of the sub-packages stay consistent."""

from __future__ import annotations

import unittest

import flowkit


class PublicApiTest(unittest.TestCase):
    """Guards the export lists in the package __init__ files."""

    def test_every_exported_name_resolves(self) -> None:
        missing = [name for name in flowkit.__all__ if not hasattr(flowkit, name)]
        self.assertEqual(missing, [])

    def test_all_has_no_duplicates(self) -> None:
        self.assertEqual(len(flowkit.__all__), len(set(flowkit.__all__)))

    def test_subpackage_exports_resolve(self) -> None:
        from flowkit import actions, connectors

        for package in (actions, connectors):
            exported: list[str] = list(getattr(package, "__all__", []))
            self.assertEqual([n for n in exported if not hasattr(package, n)], [], package.__name__)
