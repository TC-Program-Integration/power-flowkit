"""Tests that a project with one solution, the old single-object format, builds as before: zip name, flow ids, flows.json."""

import json
import tempfile
import unittest
from pathlib import Path

from flowkit import load_settings, solutions_for, write_project
from tests.helpers import flows_by_folder, home_settings, load_example, solution


class CompatTest(unittest.TestCase):
    """A single solution gets the zip name and workflow ids it had before several solutions existed."""

    def test_the_zip_name_is_unchanged(self):
        self.assertEqual(solution(load_example("stale-visits")).zip_name(), "TestFlows_1_0_0_0.zip")

    def test_the_derived_ids_are_unchanged_for_a_single_solution(self):
        settings = load_settings(home_settings(uniqueName="MyProjectFlows", displayName="My project flows"))
        solutions, warnings = solutions_for(settings, flows_by_folder(), {"stale-visits", "overdue-tasks"})
        stale, overdue = solutions[0].flows
        self.assertEqual(stale.id(solutions[0]), "588d3786-7a75-50bf-a233-60051c8aa3dd")
        self.assertEqual(overdue.id(solutions[0]), "9b898176-5724-5bb8-8793-4f4962f3f13e")
        self.assertEqual(warnings, [])

    def test_flows_json_keeps_its_three_keys_and_adds_solutions(self):
        settings = load_settings(home_settings(uniqueName="MyProjectFlows"))
        solutions, _ = solutions_for(settings, flows_by_folder(), {"stale-visits", "overdue-tasks"})
        with tempfile.TemporaryDirectory() as out:
            written = write_project(solutions, Path(out))
            listing = json.loads((Path(out) / "flows.json").read_text(encoding="utf-8"))
            self.assertEqual([path.name for _, path in written], ["MyProjectFlows_1_0_0_0.zip"])
        for entry in listing:
            self.assertLessEqual({"key", "name", "workflowId"}, set(entry))
            self.assertEqual(entry["solutions"], ["MyProjectFlows"])
