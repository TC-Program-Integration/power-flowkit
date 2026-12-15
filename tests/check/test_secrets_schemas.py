"""check(): literal secrets in Http actions, and the opt-in Dataverse schema snapshot."""

import unittest
from typing import Any

from flowkit import Flow, chain, check, connector, http, recurrence

SCHEMA: dict[str, Any] = {
    "entities": {
        "contoso_tasks": {"columns": ["contoso_name", "contoso_status"], "choices": {"contoso_status": [1, 2]}}
    }
}


def secrets(**kwargs: Any) -> list[str]:
    """check() of a flow with one Http action built from `kwargs`."""
    flow = Flow(
        name="T", key="T", trigger=recurrence(), actions=chain({"Call": http("GET", "https://x.example", **kwargs)})
    )
    return [p for p in check(flow.definition()) if "Call" in p]


def dataverse_problems(parameters: dict[str, Any]) -> list[str]:
    """check() with SCHEMA of a flow with one Dataverse action."""
    action = connector("shared_commondataserviceforapps", "ListRecords", parameters)
    flow = Flow(name="T", key="T", trigger=recurrence(), actions=chain({"List": action}))
    return check(flow.definition(), SCHEMA)


class SecretTest(unittest.TestCase):
    """Literal credentials are reported; expressions are not."""

    def test_bearer_literal(self) -> None:
        self.assertEqual(len(secrets(headers={"Authorization": "Bearer abcdefghijkl"})), 1)

    def test_basic_literal(self) -> None:
        self.assertEqual(len(secrets(headers={"Authorization": "Basic dXNlcjpwYXNz"})), 1)

    def test_expression_is_fine(self) -> None:
        self.assertEqual(secrets(headers={"Authorization": "@parameters('Token')"}), [])
        self.assertEqual(secrets(headers={"Authorization": "Bearer @{body('Get')?['t']}"}), [])

    def test_api_key_header_and_query(self) -> None:
        self.assertEqual(len(secrets(headers={"x-api-key": "k"})), 1)
        self.assertEqual(len(secrets(queries={"api_key": "k"})), 1)

    def test_uri_secret(self) -> None:
        flow = Flow(
            name="T",
            key="T",
            trigger=recurrence(),
            actions=chain({"Call": http("GET", "https://x.example/a?password=hunter2")}),
        )
        self.assertEqual(len([p for p in check(flow.definition()) if "password" in p]), 1)

    def test_opaque_literal(self) -> None:
        self.assertEqual(len(secrets(headers={"X-Thing": "a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8"})), 1)

    def test_plain_values_are_fine(self) -> None:
        self.assertEqual(secrets(headers={"Accept": "application/json"}, queries={"page": "2"}), [])


class SchemaTest(unittest.TestCase):
    """Without a snapshot nothing is checked; with one, tables, columns and choices are."""

    def test_valid(self) -> None:
        params = {"entityName": "contoso_tasks", "$select": "contoso_name", "$filter": "contoso_status eq 1"}
        self.assertEqual(dataverse_problems(params), [])

    def test_unknown_table(self) -> None:
        self.assertEqual(len(dataverse_problems({"entityName": "nope"})), 1)

    def test_unknown_columns(self) -> None:
        params = {
            "entityName": "contoso_tasks",
            "$select": "contoso_name,bad",
            "$filter": "worse eq 'x'",
            "item/oops": 1,
        }
        self.assertEqual(len(dataverse_problems(params)), 3)

    def test_unknown_choice_value(self) -> None:
        params = {"entityName": "contoso_tasks", "$filter": "contoso_status eq 9", "item/contoso_status": 7}
        self.assertEqual(len(dataverse_problems(params)), 2)

    def test_expression_table_and_no_snapshot(self) -> None:
        self.assertEqual(dataverse_problems({"entityName": "@triggerBody()?['t']"}), [])
        action = connector("shared_commondataserviceforapps", "ListRecords", {"entityName": "nope"})
        flow = Flow(name="T", key="T", trigger=recurrence(), actions=chain({"List": action}))
        self.assertEqual(check(flow.definition()), [])
