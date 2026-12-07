"""Tests for the condition builders."""

import unittest

from flowkit import (
    and_,
    equals,
    greater,
    is_empty,
    is_null,
    not_,
    or_,
)


class ExpressionTest(unittest.TestCase):
    """The builders give the shapes an If action takes."""

    def test_shapes(self):
        self.assertEqual(
            and_(equals("@a", 1), not_(greater("@b", 2))),
            {"and": [{"equals": ["@a", 1]}, {"not": {"greater": ["@b", 2]}}]},
        )
        self.assertEqual(or_(is_empty("@x"))["or"], [{"equals": ["@empty(x)", True]}])

    def test_is_null_never_calls_empty_on_a_number(self):
        """A choice or a number is an integer when set, and empty() fails the run on an integer: equals(x, null) does not."""
        self.assertEqual(is_null("@x?['choice']"), {"equals": ["@x?['choice']", None]})
        self.assertEqual(is_null("x"), {"equals": ["@x", None]})
        self.assertNotIn("empty", str(is_null("@x")))
