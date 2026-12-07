"""Tests for ordering: when() and chain()."""

import unittest

from flowkit import (
    ANY_STATUS,
    catch,
    chain,
    compose,
    failed,
    ok,
    when,
)
from tests.helpers import run_after


class WhenTest(unittest.TestCase):
    """when() names the statuses an action runs after."""

    def test_no_status_means_any_status(self):
        self.assertEqual(when("A"), {"A": ANY_STATUS})
        self.assertEqual(when("A", "Failed", "TimedOut"), {"A": ["Failed", "TimedOut"]})


class ChainTest(unittest.TestCase):
    """chain() orders the actions and leaves error handlers alone."""

    def test_runs_actions_in_order_and_skips_handlers(self):
        actions = chain({"A": compose(1), "B": compose(2), **catch("B", "Errors"), "C": compose(3)})
        self.assertEqual(run_after(actions, "A"), {})
        self.assertEqual(run_after(actions, "B"), ok("A"))
        self.assertEqual(run_after(actions, "Record_error_B"), failed("B"))
        self.assertEqual(run_after(actions, "C"), ok("B"))
