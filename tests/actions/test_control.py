"""Tests for control actions: try/catch, scope, switch, loops, waiting and parallel branches."""

import unittest
from typing import Any

from flowkit import (
    ANY_STATUS,
    compose,
    delay,
    delay_until,
    do_until,
    increment_variable,
    init_variable,
    ok,
    parallel,
    scope,
    switch,
    try_catch,
)
from tests.helpers import get, problems


class TryCatchTest(unittest.TestCase):
    """try_catch() builds the three scopes of the pattern."""

    def setUp(self):
        self.blocks = try_catch(
            "Sync", {"Do": compose(1)}, {"Handle": compose("@{result('Try_Sync')}")}, {"Clean": compose(2)}
        )

    def test_makes_three_scopes_in_order(self):
        self.assertEqual(list(self.blocks), ["Try_Sync", "Catch_Sync", "Finally_Sync"])
        self.assertTrue(all(get(block, "type") == "Scope" for block in self.blocks.values()))

    def test_catch_runs_only_on_failure_and_finally_always(self):
        self.assertEqual(get(self.blocks, "Catch_Sync", "runAfter"), {"Try_Sync": ["Failed", "TimedOut"]})
        self.assertEqual(
            get(self.blocks, "Finally_Sync", "runAfter"), {"Try_Sync": ANY_STATUS, "Catch_Sync": ANY_STATUS}
        )

    def test_finally_is_optional(self):
        self.assertEqual(list(try_catch("X", {"A": compose(1)}, {"B": compose(2)})), ["Try_X", "Catch_X"])

    def test_passes_check_with_result(self):
        self.assertEqual(problems(self.blocks), [])


class ScopeAndSwitchTest(unittest.TestCase):
    """scope() and switch() build their bodies, and check() looks inside them."""

    def test_scope_chains_its_actions(self):
        block = scope({"A": compose(1), "B": compose(2)})
        self.assertEqual(get(block, "actions", "B", "runAfter"), {"A": ["Succeeded"]})

    def test_switch_keeps_the_type_of_the_case_value(self):
        block = switch("@x", {2: {"Urgent": compose(1)}})
        self.assertEqual(get(block, "cases", "Case_1", "case"), 2)

    def test_switch_names_the_cases_and_has_a_default(self):
        block = switch(
            "@triggerBody()?['kind']", {"a": {"One": compose(1)}, "b": {"Two": compose(2)}}, {"Else": compose(0)}
        )
        self.assertEqual(get(block, "cases", "Case_1", "case"), "a")
        self.assertIn("Two", get(block, "cases", "Case_2", "actions"))
        self.assertIn("Else", get(block, "default", "actions"))

    def test_check_looks_inside_cases_and_default(self):
        bad = {"One": compose(1), "Two": {**compose(2), "runAfter": {"Missing": ["Succeeded"]}}}
        found = problems({"Pick": switch("@x", {"a": bad})})
        self.assertEqual(found, ["Pick/Case_1/Two: runAfter 'Missing' is not in the same scope"])
        found = problems({"Pick": switch("@x", {}, {"Bad": {**compose(1), "runAfter": {"Nope": ["Succeeded"]}}})})
        self.assertIn("Pick/default/Bad: runAfter 'Nope' is not in the same scope", found)


class LoopAndWaitTest(unittest.TestCase):
    """do_until(), delay() and the variable counters."""

    def test_do_until_has_both_limits(self):
        block = do_until("@equals(variables('Done'), true)", {"Poll": compose(1)})
        self.assertEqual(get(block, "limit"), {"count": 60, "timeout": "PT1H"})
        self.assertEqual(get(do_until("@x", {"A": compose(1)}, count=5, timeout="PT5M"), "limit", "count"), 5)

    def test_delays(self):
        self.assertEqual(get(delay(5), "inputs"), {"interval": {"count": 5, "unit": "Minute"}})
        self.assertEqual(
            get(delay_until("2026-01-01T00:00:00Z"), "inputs"), {"until": {"timestamp": "2026-01-01T00:00:00Z"}}
        )

    def test_counter_needs_an_initialized_variable(self):
        found = problems({"Count": increment_variable("Missing")})
        self.assertEqual(found, ["IncrementVariable 'Missing': not initialized"])
        self.assertEqual(problems({"Init": init_variable("N", "integer"), "Count": increment_variable("N", 2)}), [])


class ParallelTest(unittest.TestCase):
    """parallel() branches share a runAfter."""

    def test_parallel_branches_start_together(self):
        branches: Any = parallel(ok("First"), {"A": compose(1), "B": compose(2)})
        self.assertEqual(branches["A"]["runAfter"], {"First": ["Succeeded"]})
        self.assertEqual(branches["B"]["runAfter"], branches["A"]["runAfter"])
        self.assertIsNot(branches["A"]["runAfter"], branches["B"]["runAfter"])
