"""Tests for the required choice values and a flow that uses the choice lookup."""

import unittest
from typing import Any

from flowkit import (
    Flow,
    chain,
    check,
    choice_lookup,
    choice_value_expr,
    choice_value_text,
    compose,
    http_request_trigger,
    require_choice_values,
)


class RequireChoiceValuesTest(unittest.TestCase):
    """require_choice_values() ends the run as Failed when a key is null."""

    def test_condition_checks_each_key_for_null(self):
        keys = [("account", "statuscode", "Active"), ("account", "statuscode", "Inactive")]
        block: Any = require_choice_values(keys)
        self.assertEqual(list(block), ["If_Choice_values_missing"])
        expression: Any = block["If_Choice_values_missing"]["expression"]
        self.assertEqual(
            expression,
            {
                "or": [
                    {"equals": ["@outputs('Choice_values')?['account|statuscode|Active']", None]},
                    {"equals": ["@outputs('Choice_values')?['account|statuscode|Inactive']", None]},
                ]
            },
        )

    def test_terminate_is_failed_with_code_and_message_listing_missing_keys(self):
        block: Any = require_choice_values([("account", "statuscode", "Active"), ("account", "statuscode", "Inactive")])
        then: Any = block["If_Choice_values_missing"]["actions"]
        self.assertEqual(list(then), ["Terminate_Choice_values_missing"])
        inputs: Any = then["Terminate_Choice_values_missing"]["inputs"]
        self.assertEqual(inputs["runStatus"], "Failed")
        self.assertEqual(inputs["runError"]["code"], "ChoiceValueMissing")
        self.assertEqual(
            inputs["runError"]["message"],
            "@{concat('Choice values not found in stringmap: ', "
            "if(equals(outputs('Choice_values')?['account|statuscode|Active'], null), 'account|statuscode|Active; ', ''), "
            "if(equals(outputs('Choice_values')?['account|statuscode|Inactive'], null), 'account|statuscode|Inactive; ', ''))}",
        )
        self.assertNotIn("variables(", inputs["runError"]["message"])

    def test_name_is_used_everywhere(self):
        block: Any = require_choice_values([("account", "statuscode", "Active")], name="Status")
        self.assertEqual(list(block), ["If_Status_missing"])
        self.assertEqual(list(block["If_Status_missing"]["actions"]), ["Terminate_Status_missing"])
        self.assertIn("outputs('Status')", block["If_Status_missing"]["expression"]["or"][0]["equals"][0])

    def test_needs_a_key(self):
        with self.assertRaises(ValueError):
            require_choice_values([])


class ChoiceFlowTest(unittest.TestCase):
    """A flow that uses the lookup, the check and a value passes check()."""

    def test_built_flow_checks(self):
        keys = [("account", "statuscode", "Active")]
        flow = Flow(
            name="Status",
            key="Status",
            trigger=http_request_trigger(),
            actions=chain(
                {
                    **choice_lookup([("account", "statuscode")]),
                    **require_choice_values(keys),
                    "Active": compose(choice_value_expr("account", "statuscode", "Active")),
                    "Message": compose(f"Status is {choice_value_text('account', 'statuscode', 'Active')}"),
                }
            ),
        )
        self.assertEqual(check(flow.definition()), [])
