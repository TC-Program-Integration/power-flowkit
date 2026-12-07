"""Tests for check(): unknown names, null(), duplicate variables."""

import unittest

from flowkit import (
    Flow,
    chain,
    check,
    compose,
    init_variable,
    manual_trigger,
    ok,
    recurrence,
    set_variable,
)


class CheckTest(unittest.TestCase):
    """check() finds what the designer would only show at run time."""

    def test_reports_unknown_actions_and_variables(self):
        actions = chain({"A": compose("@outputs('Nope')"), "B": set_variable("x", 1), "C": compose(1, after=ok("Z"))})
        problems = check(Flow(name="T", key="T", trigger=recurrence(), actions=actions).definition())
        self.assertEqual(len(problems), 3, problems)


class NullTest(unittest.TestCase):
    """null is a literal in Power Automate, not a function."""

    def test_check_rejects_null_as_a_function(self):
        actions = chain({"A": compose("@if(true, 1, null())")})
        problems = check(Flow(name="T", key="T", trigger=recurrence(), actions=actions).definition())
        self.assertEqual(len(problems), 1, problems)
        self.assertIn("null()", problems[0])


class DuplicateVariableTest(unittest.TestCase):
    """A variable initialized twice is reported."""

    def test_duplicate_variable(self):
        flow = Flow(
            name="T",
            key="T",
            trigger=manual_trigger(),
            actions=chain({"One": init_variable("X"), "Two": init_variable("X", "string")}),
        )
        self.assertEqual(check(flow.definition()), ["Two: variable 'X' is initialized more than once"])
