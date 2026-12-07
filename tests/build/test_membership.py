"""Tests for solutions_for(): which solution holds which flow, the fixed workflow_id rule and the prefix warning."""

import unittest
import uuid
from dataclasses import replace

from flowkit import Flow, load_settings, solutions_for
from tests.helpers import extra_solution, flows_by_folder, home_settings

KNOWN = {"stale-visits", "overdue-tasks"}
FIXED = "11111111-1111-4111-8111-111111111111"


def fixed(flows: dict[str, Flow]) -> dict[str, Flow]:
    """The same flows, with stale-visits given a fixed workflow_id (needed when it is in two solutions)."""
    flows["stale-visits"] = replace(flows["stale-visits"], workflow_id=FIXED)
    return flows


class MembershipTest(unittest.TestCase):
    """Which flows go into which solution, and the rules for a flow that is in more than one."""

    def test_a_flow_in_two_solutions_needs_a_fixed_workflow_id(self):
        settings = load_settings(home_settings(solutions=[extra_solution()]))
        with self.assertRaisesRegex(ValueError, "no workflow_id"):
            solutions_for(settings, flows_by_folder(), KNOWN)

    def test_the_error_names_the_solutions_and_the_folder(self):
        settings = load_settings(home_settings(solutions=[extra_solution()]))
        with self.assertRaisesRegex(ValueError, r"in the solutions Home, Extra.*flows/stale-visits/flow.py"):
            solutions_for(settings, flows_by_folder(), KNOWN)

    def test_a_shared_flow_with_a_fixed_workflow_id_is_in_both_solutions(self):
        settings = load_settings(home_settings(solutions=[extra_solution()]))
        solutions, warnings = solutions_for(settings, fixed(flows_by_folder()), KNOWN)
        self.assertEqual([s.unique_name for s in solutions], ["Home", "Extra"])
        self.assertEqual([f.key for f in solutions[0].flows], ["StaleVisits", "OverdueTasks"])
        self.assertEqual([f.key for f in solutions[1].flows], ["StaleVisits"])
        self.assertEqual(warnings, [])

    def test_a_home_without_a_flows_list_holds_every_loaded_flow(self):
        settings = load_settings(home_settings())
        solutions, _ = solutions_for(settings, flows_by_folder(), KNOWN)
        self.assertEqual(len(solutions), 1)
        self.assertEqual([f.key for f in solutions[0].flows], ["StaleVisits", "OverdueTasks"])

    def test_the_extra_solution_points_at_the_home_for_ids_and_prefix(self):
        settings = load_settings(home_settings(solutions=[extra_solution(prefix="other")]))
        solutions, _ = solutions_for(settings, fixed(flows_by_folder()), KNOWN)
        self.assertIsNone(solutions[0].home_unique_name)
        self.assertEqual(solutions[1].home_unique_name, "Home")
        self.assertEqual((solutions[1].flow_prefix, solutions[1].prefix), ("test", "other"))

    def test_a_prefix_that_differs_from_the_home_is_a_warning(self):
        settings = load_settings(home_settings(solutions=[extra_solution(prefix="other")]))
        _, warnings = solutions_for(settings, fixed(flows_by_folder()), KNOWN)
        self.assertEqual(len(warnings), 1)
        self.assertIn('the prefix "other"', warnings[0])
        self.assertIn('("test")', warnings[0])
        self.assertIn("Close stale site visits", warnings[0])

    def test_no_warning_when_the_extra_shares_no_flow_with_the_home(self):
        settings = load_settings(home_settings(flows=["overdue-tasks"], solutions=[extra_solution(prefix="other")]))
        solutions, warnings = solutions_for(settings, flows_by_folder(), KNOWN)
        self.assertEqual(warnings, [])
        self.assertEqual([f.key for f in solutions[1].flows], ["StaleVisits"])

    def test_an_extra_solution_with_no_loaded_flow_comes_back_empty(self):
        settings = load_settings(
            home_settings(flows=["overdue-tasks"], solutions=[extra_solution(flows=["intake-webhook"])])
        )
        solutions, _ = solutions_for(settings, flows_by_folder(), KNOWN | {"intake-webhook"})
        self.assertEqual(solutions[1].flows, [])

    def test_the_derived_id_is_the_same_in_every_solution(self):
        settings = load_settings(home_settings(flows=["overdue-tasks"], solutions=[extra_solution()]))
        solutions, _ = solutions_for(settings, flows_by_folder(), KNOWN)
        flow = solutions[1].flows[0]
        expected = str(uuid.uuid5(uuid.NAMESPACE_URL, "pp-starter/Home/StaleVisits"))
        self.assertEqual(flow.id(solutions[0]), expected)
        self.assertEqual(flow.id(solutions[1]), expected)
