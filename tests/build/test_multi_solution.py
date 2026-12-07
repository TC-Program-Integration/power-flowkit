"""Tests for write_project(): one zip per solution, a shared flow's JSON the same in each, and out/flows.json."""

import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from flowkit import EnvironmentVariable, Flow, Solution, load_settings, solutions_for, write_project
from tests.helpers import extra_solution, flows_by_folder, home_settings, load_example, read_zip

KNOWN = {"stale-visits", "overdue-tasks"}
FIXED = "11111111-1111-4111-8111-111111111111"
SHARED_JSON = f"Workflows/Closestalesitevisits-{FIXED}.json"


def project(extra_prefix: str = "test", overdue: Flow | None = None) -> list[Solution]:
    """Home (both flows) and Extra (stale-visits only). stale-visits has a fixed id, so it may be in both."""
    flows = flows_by_folder()
    flows["stale-visits"] = replace(flows["stale-visits"], workflow_id=FIXED)
    if overdue is not None:
        flows["overdue-tasks"] = overdue
    settings = load_settings(home_settings(solutions=[extra_solution(prefix=extra_prefix)]))
    solutions, _ = solutions_for(settings, flows, KNOWN)
    return solutions


class WriteProjectTest(unittest.TestCase):
    """The build of a project with two solutions, one of them sharing a flow with the other."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.out = Path(tmp.name)

    def test_one_zip_per_solution(self):
        written = write_project(project(), self.out)
        self.assertEqual([path.name for _, path in written], ["Home_1_0_0_0.zip", "Extra_2_0_0_0.zip"])
        self.assertTrue(all(path.exists() for _, path in written))

    def test_the_shared_flow_has_the_same_workflow_json_in_both_zips(self):
        write_project(project(), self.out)
        home = read_zip(self.out / "Home_1_0_0_0.zip")
        extra = read_zip(self.out / "Extra_2_0_0_0.zip")
        self.assertEqual(home[SHARED_JSON], extra[SHARED_JSON])

    def test_each_zip_holds_only_its_own_flows_and_references(self):
        write_project(project(), self.out)
        home = read_zip(self.out / "Home_1_0_0_0.zip")
        extra = read_zip(self.out / "Extra_2_0_0_0.zip")
        self.assertEqual(len([n for n in home if n.startswith("Workflows/")]), 2)
        self.assertEqual(len([n for n in extra if n.startswith("Workflows/")]), 1)
        home_refs = home["customizations.xml"].decode()
        extra_refs = extra["customizations.xml"].decode()
        self.assertIn("test_OverdueTasksDataverse", home_refs)
        self.assertNotIn("test_OverdueTasksDataverse", extra_refs)
        self.assertIn("test_StaleVisitsDataverse", extra_refs)

    def test_each_zip_holds_only_its_own_variables(self):
        variable = EnvironmentVariable(schema_name="test_OverdueMailbox", display_name="Overdue mailbox")
        overdue = replace(load_example("overdue-tasks"), environment_variables=[variable])
        write_project(project(overdue=overdue), self.out)
        home = read_zip(self.out / "Home_1_0_0_0.zip")
        extra = read_zip(self.out / "Extra_2_0_0_0.zip")
        definition = "environmentvariabledefinitions/test_OverdueMailbox/environmentvariabledefinition.xml"
        self.assertIn(definition, home)
        self.assertNotIn(definition, extra)

    def test_flow_json_uses_the_home_prefix_even_for_an_extra_with_another_prefix(self):
        write_project(project(extra_prefix="other"), self.out)
        flow_json = json.loads((self.out / "StaleVisits" / "flow.json").read_text(encoding="utf-8"))
        references = flow_json["properties"]["connectionReferences"]
        logical = {r["connection"]["connectionReferenceLogicalName"] for r in references.values()}
        self.assertEqual(logical, {"test_StaleVisitsDataverse"})
        extra = read_zip(self.out / "Extra_2_0_0_0.zip")
        self.assertIn(b"test_StaleVisitsDataverse", extra["customizations.xml"])

    def test_flows_json_lists_every_solution_a_flow_is_in(self):
        write_project(project(), self.out)
        listing = {entry["key"]: entry for entry in json.loads((self.out / "flows.json").read_text(encoding="utf-8"))}
        self.assertEqual(listing["StaleVisits"]["solutions"], ["Home", "Extra"])
        self.assertEqual(listing["StaleVisits"]["workflowId"], FIXED)
        self.assertEqual(listing["OverdueTasks"]["solutions"], ["Home"])

    def test_only_one_solution_writes_its_zip_and_its_flows(self):
        written = write_project(project(), self.out, only="Extra")
        self.assertEqual([solution.unique_name for solution, _ in written], ["Extra"])
        self.assertTrue((self.out / "Extra_2_0_0_0.zip").exists())
        self.assertFalse((self.out / "Home_1_0_0_0.zip").exists())
        self.assertFalse((self.out / "OverdueTasks").exists())
        listing = json.loads((self.out / "flows.json").read_text(encoding="utf-8"))
        self.assertEqual([entry["key"] for entry in listing], ["StaleVisits"])
        self.assertEqual(listing[0]["solutions"], ["Home", "Extra"])

    def test_an_unknown_only_solution_is_an_error(self):
        with self.assertRaisesRegex(ValueError, 'No solution named "Nope"'):
            write_project(project(), self.out, only="Nope")
