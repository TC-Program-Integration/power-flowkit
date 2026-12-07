"""Tests for ending a run: terminate_with_list() and Terminate rules."""

import json
import unittest

from flowkit import (
    Flow,
    chain,
    check,
    init_variable,
    recurrence,
    terminate_failed,
    terminate_with_list,
)


class TerminateTest(unittest.TestCase):
    """A Terminate cannot read variables(); terminate_with_list() goes through a Compose."""

    def test_terminate_with_list_reads_the_variable_in_a_compose(self):
        actions = chain({"Init": init_variable("Errors"), **terminate_with_list("Errors", "Bad", "Report")})
        self.assertEqual(check(Flow(name="T", key="T", trigger=recurrence(), actions=actions).definition()), [])
        self.assertIn("variables('Errors')", json.dumps(actions["Report_message"]))
        self.assertNotIn("variables(", json.dumps(actions["Report"]))

    def test_check_rejects_variables_inside_a_terminate(self):
        actions = chain(
            {"Init": init_variable("Errors"), "Stop": terminate_failed("Bad", "@{join(variables('Errors'), ',')}")}
        )
        problems = check(Flow(name="T", key="T", trigger=recurrence(), actions=actions).definition())
        self.assertEqual(len(problems), 1, problems)
        self.assertIn("Terminate cannot evaluate variables()", problems[0])
