"""Tests for the check() rules that catch expressions Power Automate would refuse."""

import unittest

from flowkit import Actions, Flow, Json, chain, check, compose, foreach, init_variable, recurrence, scope
from flowkit.check.rules import expression_problems, expressions


def problems_of(actions: Actions) -> list[str]:
    """check() of a one-trigger flow made of `actions`."""
    return check(Flow(name="T", key="T", trigger=recurrence(), actions=actions).definition())


class ExpressionTest(unittest.TestCase):
    """Expressions are found in whole "@..." strings and in @{...} parts of a string."""

    def test_finds_whole_and_embedded_expressions(self):
        value: Json = {"a": "@utcNow()", "b": "Hi @{toUpper('x')} and @{length('ab')}", "c": "@@literal"}
        self.assertEqual(list(expressions(value)), ["utcNow()", "toUpper('x')", "length('ab')"])

    def test_function_names_ignore_case(self):
        self.assertEqual(expression_problems("tolower(formatDateTime(utcNow(), 'yyyy'))"), [])

    def test_reports_an_unknown_function(self):
        self.assertEqual(expression_problems("toTitle('x')"), ["toTitle(): not a Power Automate expression function"])

    def test_words_inside_quotes_are_not_functions(self):
        self.assertEqual(expression_problems("concat('call me (maybe)', 'it''s fine')"), [])

    def test_reports_unbalanced_parentheses_and_quotes(self):
        self.assertIn("@{concat('a', 'b'}: '(' and ')' do not match", expression_problems("concat('a', 'b'"))
        self.assertIn("@{concat('a}: a quote is not closed", expression_problems("concat('a"))

    def test_check_reports_expression_problems_in_actions(self):
        self.assertEqual(
            problems_of(chain({"A": compose("@{sum(1, 2)}")})), ["sum(): not a Power Automate expression function"]
        )


class ScopeRuleTest(unittest.TestCase):
    """Variables are initialized at the top; items() only works inside its loop."""

    def test_initialize_variable_inside_a_scope(self):
        actions = chain({"Group": scope(chain({"Init": init_variable("x")}))})
        self.assertEqual(
            problems_of(actions),
            ["Group/Init: Initialize variable must be at the top level, not inside a scope or loop"],
        )

    def test_items_inside_its_loop_is_fine(self):
        actions = chain({"Each": foreach("@createArray(1, 2)", chain({"Show": compose("@items('Each')")}))})
        self.assertEqual(problems_of(actions), [])

    def test_items_outside_its_loop(self):
        actions = chain(
            {
                "Each": foreach("@createArray(1, 2)", chain({"Show": compose("@items('Each')")})),
                "After": compose("@items('Each')"),
            }
        )
        self.assertEqual(
            problems_of(actions), ["items('Each'): used outside the 'Each' loop; save the value in a variable first"]
        )
