"""Tests for the choice-value lookup and the value expressions."""

import unittest
from typing import Any

from flowkit import (
    ChoiceColumn,
    Flow,
    chain,
    check,
    choice_lookup,
    choice_value,
    choice_value_expr,
    choice_value_text,
    http_request_trigger,
)


def lookup_actions(columns: list[ChoiceColumn], name: str = "Choice_values") -> dict[str, Any]:
    """The three lookup actions, chained the way a flow chains them."""
    return chain(choice_lookup(columns, name))


class ChoiceLookupTest(unittest.TestCase):
    """choice_lookup() builds the three actions that turn the stringmap rows into one object."""

    def test_filter_for_one_column(self):
        actions: Any = lookup_actions([("account", "statuscode")])
        self.assertEqual(
            actions["List_Choice_values"]["inputs"]["parameters"]["$filter"],
            "langid eq 1033 and ((objecttypecode eq '@{replace('account', '''', '''''')}' "
            "and attributename eq '@{replace('statuscode', '''', '''''')}'))",
        )

    def test_filter_for_several_columns(self):
        actions: Any = lookup_actions([("account", "statuscode"), ("contact", "gendercode")], name="Other")
        self.assertEqual(
            actions["List_Other"]["inputs"]["parameters"]["$filter"],
            "langid eq 1033 and ((objecttypecode eq '@{replace('account', '''', '''''')}' "
            "and attributename eq '@{replace('statuscode', '''', '''''')}') or "
            "(objecttypecode eq '@{replace('contact', '''', '''''')}' "
            "and attributename eq '@{replace('gendercode', '''', '''''')}'))",
        )

    def test_language_and_entity(self):
        actions: Any = lookup_actions([("account", "statuscode")])
        parameters = actions["List_Choice_values"]["inputs"]["parameters"]
        self.assertEqual(parameters["entityName"], "stringmaps")
        self.assertEqual(parameters["$select"], "objecttypecode,attributename,attributevalue,value")
        french: Any = chain(choice_lookup([("account", "statuscode")], language=1036))
        self.assertIn("langid eq 1036 and", french["List_Choice_values"]["inputs"]["parameters"]["$filter"])

    def test_select_builds_one_text_per_option_with_escaped_label(self):
        actions: Any = lookup_actions([("account", "statuscode")])
        self.assertEqual(
            actions["Select_Choice_values"]["inputs"]["from"], "@outputs('List_Choice_values')?['body/value']"
        )
        self.assertEqual(
            actions["Select_Choice_values"]["inputs"]["select"],
            r"""@concat('"', item()?['objecttypecode'], '|', item()?['attributename'], '|', """
            r"""replace(replace(item()?['value'], '\', '\\'), '"', '\"'), '":', string(item()?['attributevalue']))""",
        )

    def test_compose_makes_the_object(self):
        actions: Any = lookup_actions([("account", "statuscode")])
        self.assertEqual(
            actions["Choice_values"]["inputs"], "@json(concat('{', join(body('Select_Choice_values'), ','), '}'))"
        )
        self.assertEqual(actions["Choice_values"]["type"], "Compose")

    def test_actions_are_chained_in_order(self):
        actions: Any = lookup_actions([("account", "statuscode")])
        self.assertEqual(actions["List_Choice_values"]["runAfter"], {})
        self.assertEqual(actions["Select_Choice_values"]["runAfter"], {"List_Choice_values": ["Succeeded"]})
        self.assertEqual(actions["Choice_values"]["runAfter"], {"Select_Choice_values": ["Succeeded"]})

    def test_names_come_from_name(self):
        actions: Any = choice_lookup([("account", "statuscode")], name="Status")
        self.assertEqual(list(actions), ["List_Status", "Select_Status", "Status"])
        self.assertIn("Select_Status", actions["Status"]["inputs"])
        self.assertEqual(actions["Status"]["inputs"], "@json(concat('{', join(body('Select_Status'), ','), '}'))")

    def test_two_lookups_in_one_chain(self):
        actions: Any = chain(
            {**choice_lookup([("account", "statuscode")]), **choice_lookup([("contact", "gendercode")], "Genders")}
        )
        self.assertEqual(
            list(actions),
            [
                "List_Choice_values",
                "Select_Choice_values",
                "Choice_values",
                "List_Genders",
                "Select_Genders",
                "Genders",
            ],
        )
        self.assertEqual(actions["Select_Genders"]["runAfter"], {"List_Genders": ["Succeeded"]})
        self.assertEqual(actions["List_Genders"]["runAfter"], {"Choice_values": ["Succeeded"]})
        flow = Flow(name="T", key="T", trigger=http_request_trigger(), actions=actions)
        self.assertEqual(check(flow.definition()), [])

    def test_the_next_action_runs_after_the_object(self):
        """The action after the lookup reads the object, so it must run after it, not after List."""
        actions: Any = chain({**choice_lookup([("account", "statuscode")]), "Next": {"type": "Compose", "inputs": 1}})
        self.assertEqual(actions["Next"]["runAfter"], {"Choice_values": ["Succeeded"]})

    def test_invalid_names_raise(self):
        with self.assertRaises(ValueError):
            choice_lookup([])
        with self.assertRaises(ValueError):
            choice_lookup([("account", "status code")])
        with self.assertRaises(ValueError):
            choice_lookup([("account", "statuscode")], name="1st")


class ChoiceValueTest(unittest.TestCase):
    """The expressions that read one option's number."""

    def test_value_body(self):
        self.assertEqual(
            choice_value("account", "statuscode", "Active"),
            "outputs('Choice_values')?['account|statuscode|Active']",
        )

    def test_whole_value_and_text(self):
        self.assertEqual(
            choice_value_expr("account", "statuscode", "Active"),
            "@outputs('Choice_values')?['account|statuscode|Active']",
        )
        self.assertEqual(
            choice_value_text("account", "statuscode", "Active"),
            "@{outputs('Choice_values')?['account|statuscode|Active']}",
        )

    def test_name_is_used(self):
        self.assertEqual(
            choice_value("account", "statuscode", "Active", "Status"), "outputs('Status')?['account|statuscode|Active']"
        )

    def test_apostrophe_in_label_is_doubled(self):
        self.assertEqual(
            choice_value("account", "pidev_region", "Ontario's office"),
            "outputs('Choice_values')?['account|pidev_region|Ontario''s office']",
        )

    def test_double_quote_in_label_is_kept_in_the_key(self):
        self.assertEqual(
            choice_value("account", "pidev_kind", 'Say "hi"'),
            "outputs('Choice_values')?['account|pidev_kind|Say \"hi\"']",
        )
