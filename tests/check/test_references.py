"""Tests for the reference rule: an action may read only the actions that run before it."""

import unittest

from flowkit import (
    Actions,
    Flow,
    chain,
    check,
    compose,
    condition,
    ok,
    parallel,
    recurrence,
    scope,
    try_catch,
)
from flowkit.check.references import reference_problems


def problems_of(actions: Actions) -> list[str]:
    """reference_problems() of a one-trigger flow made of `actions`."""
    return reference_problems(Flow(name="T", key="T", trigger=recurrence(), actions=actions).definition())


class ReferenceRuleTest(unittest.TestCase):
    """Each read names an action on the runAfter path of the reading action, or one nested in it."""

    def test_a_valid_chain_passes(self):
        actions = chain({"A": compose(1), "B": compose("@outputs('A')"), "C": compose("@body('B')")})
        self.assertEqual(problems_of(actions), [])

    def test_a_read_of_an_action_on_a_different_branch_fails(self):
        """The bug shape: the If reads the Compose, but its runAfter names only the List before it."""
        actions = {
            "List": compose(1),
            "Choice": compose(2, after=ok("List")),
            "If": condition({"equals": ["@outputs('Choice')", 2]}, {}, after=ok("List")),
        }
        self.assertEqual(
            problems_of(actions),
            ['If reads "Choice", which does not run before it (add it to the runAfter path).'],
        )

    def test_a_read_of_an_inner_action_of_an_earlier_scope_passes(self):
        actions = chain({"Group": scope(chain({"Inner": compose(1)})), "After": compose("@outputs('Inner')")})
        self.assertEqual(problems_of(actions), [])

    def test_an_inner_action_reading_an_action_before_its_scope_passes(self):
        actions = chain({"Before": compose(1), "Group": scope(chain({"Inner": compose("@outputs('Before')")}))})
        self.assertEqual(problems_of(actions), [])

    def test_a_catch_handler_reading_an_action_in_the_try_passes(self):
        actions = chain(try_catch("X", chain({"Work": compose(1)}), chain({"Log": compose("@outputs('Work')")})))
        self.assertEqual(problems_of(actions), [])

    def test_a_parallel_branch_reading_the_other_branch_fails(self):
        actions = {
            "Start": compose(0),
            **parallel(ok("Start"), {"A": compose(1), "B": compose("@outputs('A')")}),
        }
        self.assertEqual(
            problems_of(actions),
            ['B reads "A", which does not run before it (add it to the runAfter path).'],
        )

    def test_a_read_inside_a_scope_names_the_nested_path(self):
        actions = chain({"Group": scope(chain({"A": compose("@outputs('B')"), "B": compose(1)}))})
        self.assertEqual(
            problems_of(actions),
            ['Group/A reads "B", which does not run before it (add it to the runAfter path).'],
        )

    def test_a_name_the_flow_does_not_have_is_left_to_check(self):
        """check() reports an unknown name; this rule does not report it a second time."""
        actions = chain({"A": compose("@outputs('Nope')")})
        self.assertEqual(problems_of(actions), [])
        flow = Flow(name="T", key="T", trigger=recurrence(), actions=actions)
        self.assertEqual(check(flow.definition()), ["outputs('Nope'): no action or trigger has that name"])


if __name__ == "__main__":
    unittest.main()
