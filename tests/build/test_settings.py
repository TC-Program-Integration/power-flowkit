"""Tests for flows/solution.json: the old single-object format, extra solutions and the errors for a wrong file."""

import unittest

from flowkit import load_settings, solutions_for
from flowkit.build import override_home
from tests.helpers import extra_solution, flows_by_folder, home_settings

KNOWN = {"stale-visits", "overdue-tasks"}


class SettingsTest(unittest.TestCase):
    """flows/solution.json: the home solution, extra solutions and the errors for a wrong file."""

    def test_the_old_single_object_is_the_home_solution(self):
        settings = load_settings(home_settings())
        self.assertEqual(settings.home.unique_name, "Home")
        self.assertEqual(settings.home.option_prefix, 10000)
        self.assertIsNone(settings.home.flows)
        self.assertEqual(settings.extra, [])

    def test_an_extra_solution_inherits_publisher_prefix_and_option_prefix(self):
        settings = load_settings(home_settings(solutions=[extra_solution()]))
        found = settings.extra[0]
        self.assertEqual((found.publisher, found.prefix, found.option_prefix), ("TestPublisher", "test", 10000))
        self.assertEqual(found.flows, ["stale-visits"])

    def test_an_extra_solution_can_set_its_own_prefix(self):
        settings = load_settings(home_settings(solutions=[extra_solution(prefix="other")]))
        self.assertEqual(settings.extra[0].prefix, "other")
        self.assertEqual(settings.home.prefix, "test")

    def test_an_extra_solution_needs_flows(self):
        entry = extra_solution()
        del entry["flows"]
        with self.assertRaisesRegex(ValueError, 'has no "flows"'):
            load_settings(home_settings(solutions=[entry]))

    def test_two_solutions_cannot_share_a_unique_name(self):
        with self.assertRaisesRegex(ValueError, 'named "Home"'):
            load_settings(home_settings(solutions=[extra_solution(unique_name="Home")]))

    def test_a_missing_home_key_is_named(self):
        settings = home_settings()
        del settings["publisher"]
        with self.assertRaisesRegex(ValueError, 'has no "publisher"'):
            load_settings(settings)

    def test_a_non_numeric_option_prefix_is_an_error(self):
        with self.assertRaisesRegex(ValueError, '"optionPrefix" must be a whole number'):
            load_settings(home_settings(optionPrefix="ten"))

    def test_an_unknown_flow_folder_is_an_error(self):
        settings = load_settings(home_settings(flows=["no-such-flow"]))
        with self.assertRaisesRegex(ValueError, 'unknown flow folder "no-such-flow" in "Home"'):
            solutions_for(settings, flows_by_folder(), KNOWN)

    def test_an_unknown_folder_in_an_extra_solution_is_an_error(self):
        settings = load_settings(home_settings(solutions=[extra_solution(flows=["typo"])]))
        with self.assertRaisesRegex(ValueError, 'unknown flow folder "typo" in "Extra"'):
            solutions_for(settings, flows_by_folder(), KNOWN)

    def test_the_home_flows_list_restricts_the_home_solution(self):
        settings = load_settings(home_settings(flows=["stale-visits"]))
        solutions, _ = solutions_for(settings, flows_by_folder(), KNOWN)
        self.assertEqual([f.key for f in solutions[0].flows], ["StaleVisits"])

    def test_the_override_changes_only_the_home_solution(self):
        settings = override_home(
            load_settings(home_settings(solutions=[extra_solution()])), prefix="pp2", version="3.0.0.0", publisher=None
        )
        self.assertEqual((settings.home.prefix, settings.home.version), ("pp2", "3.0.0.0"))
        self.assertEqual(settings.home.publisher, "TestPublisher")
        self.assertEqual((settings.extra[0].prefix, settings.extra[0].version), ("test", "2.0.0.0"))
