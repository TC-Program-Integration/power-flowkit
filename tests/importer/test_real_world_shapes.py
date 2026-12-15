"""Shapes seen in real flow exports: connector actions with their own apiId or authentication, and a helper that does not fit."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from typing import Any

from flowkit import connector, load_flow
from flowkit.build.diff import diff_definitions
from flowkit.importer import render_flow
from tests.helpers import get

SCHEMA = "https://schema.management.azure.com/providers/Microsoft.Logic/schemas/2016-06-01/workflowdefinition.json#"


def definition(actions: dict[str, Any]) -> dict[str, Any]:
    """A definition with a manual trigger and `actions`."""
    return {
        "$schema": SCHEMA,
        "contentVersion": "1.0.0.0",
        "parameters": {
            "$connections": {"defaultValue": {}, "type": "Object"},
            "$authentication": {"defaultValue": {}, "type": "SecureObject"},
        },
        "triggers": {
            "manual": {
                "type": "Request",
                "kind": "Button",
                "inputs": {"schema": {"type": "object", "properties": {}, "required": []}},
            }
        },
        "actions": actions,
    }


def roundtrip(actions: dict[str, Any]) -> tuple[list[str], list[str], str]:
    """Renders, loads and compares; returns (differences, unmapped, text)."""
    source = definition(actions)
    rendered = render_flow(source, "T", "T")
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp) / "t"
        folder.mkdir()
        (folder / "flow.py").write_text(rendered.text, encoding="utf-8")
        again = load_flow(folder / "flow.py").definition()
    return diff_definitions(source, again), rendered.unmapped, rendered.text


class ConnectorOptionsTest(unittest.TestCase):
    """connector() keeps the apiId and authentication an export has."""

    def test_defaults_are_unchanged(self) -> None:
        action = connector("shared_x", "Op", {})
        self.assertEqual(get(action, "inputs", "authentication"), "@parameters('$authentication')")
        self.assertEqual(get(action, "inputs", "host", "apiId"), "/providers/Microsoft.PowerApps/apis/shared_x")

    def test_overrides(self) -> None:
        action = connector(
            "shared_x_1", "Op", {}, api_id="/providers/Microsoft.PowerApps/apis/shared_x", authentication=None
        )
        self.assertNotIn("authentication", action["inputs"])  # type: ignore[operator]
        self.assertEqual(get(action, "inputs", "host", "apiId"), "/providers/Microsoft.PowerApps/apis/shared_x")


class RealWorldShapesTest(unittest.TestCase):
    """Imports of actions shaped like real exports."""

    def test_second_connection_and_missing_authentication_become_connector_calls(self) -> None:
        action = {
            "type": "OpenApiConnection",
            "inputs": {
                "host": {
                    "connectionName": "shared_excelonlinebusiness_1",
                    "operationId": "GetItems",
                    "apiId": "/providers/Microsoft.PowerApps/apis/shared_excelonlinebusiness",
                },
                "parameters": {"source": "me", "drive": "d", "file": "f", "table": "T"},
            },
            "metadata": {"operationMetadataId": "00000000-0000-0000-0000-000000000000"},
            "runAfter": {},
        }
        differences, unmapped, text = roundtrip({"Rows": action})
        self.assertEqual((differences, unmapped), ([], []), text)
        self.assertIn("api_id=", text)
        self.assertNotIn("operationMetadataId", text)

    def test_a_helper_missing_a_parameter_falls_back_to_the_generic_connector(self) -> None:
        action = {
            "type": "OpenApiConnection",
            "inputs": {
                "host": {
                    "connectionName": "shared_office365",
                    "operationId": "SendEmailV2",
                    "apiId": "/providers/Microsoft.PowerApps/apis/shared_office365",
                },
                "parameters": {
                    "emailMessage/To": "a@example.com",
                    "emailMessage/Subject": "s",
                    "emailMessage/Body": "b",
                },
                "authentication": "@parameters('$authentication')",
            },
            "runAfter": {},
        }
        differences, unmapped, text = roundtrip({"Mail": action})
        self.assertEqual((differences, unmapped), ([], []), text)
        self.assertIn("connector(", text)
        self.assertEqual(json.loads(json.dumps(action))["inputs"]["parameters"]["emailMessage/To"], "a@example.com")
