"""Importer: render -> load_flow -> to_json -> diff is empty, on the fixtures and on hand-written exports."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from typing import Any

from flowkit import check, load_flow
from flowkit.build.diff import diff_definitions
from flowkit.importer import read_flow, render_flow
from tests.helpers import load_example

PREFIX = "test"
SCHEMA = "https://schema.management.azure.com/providers/Microsoft.Logic/schemas/2016-06-01/workflowdefinition.json#"


def roundtrip(definition: dict[str, Any], references: dict[str, str] | None = None) -> tuple[list[str], list[str], str]:
    """Renders `definition`, loads the file and returns (differences, unmapped, text)."""
    rendered = render_flow(definition, "Imported", "Imported flow", references)
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp) / "imported"
        folder.mkdir()
        (folder / "flow.py").write_text(rendered.text, encoding="utf-8")
        flow = load_flow(folder / "flow.py")
        again = flow.definition()
    return diff_definitions(definition, again), rendered.unmapped, rendered.text


class FixtureRoundTripTest(unittest.TestCase):
    """The two example flows survive an import."""

    def check_fixture(self, name: str) -> None:
        definition = json.loads(json.dumps(load_example(name).definition()))
        differences, unmapped, text = roundtrip(definition)
        self.assertEqual(differences, [], text)
        self.assertEqual(unmapped, [], text)

    def test_stale_visits(self) -> None:
        self.check_fixture("stale-visits")

    def test_overdue_tasks(self) -> None:
        self.check_fixture("overdue-tasks")

    def test_connection_references_are_kept(self) -> None:
        flow = load_example("stale-visits")
        exported = json.loads(json.dumps(flow.to_json(PREFIX)))
        refs = {
            e["api"]["name"]: e["connection"]["connectionReferenceLogicalName"]
            for e in exported["properties"]["connectionReferences"].values()
        }
        rendered = render_flow(exported["properties"]["definition"], "Imported", "Imported", refs)
        for logical in refs.values():
            self.assertIn(logical, rendered.text)


class HandWrittenExportTest(unittest.TestCase):
    """tests/fixtures/designer/*.json: designer-shaped flows written by hand (no tenant data)."""

    def test_mixed_flow_roundtrips_and_reports_what_no_helper_can_carry(self) -> None:
        path = Path(__file__).resolve().parent.parent / "fixtures" / "designer" / "mixed-hand-written.json"
        imported = read_flow(path)
        differences, unmapped, text = roundtrip(dict(imported.definition), imported.connection_references)
        self.assertEqual(differences, [], text)
        self.assertEqual(unmapped, ["Call_api (Http)", "Sketchy (ApiConnectionNotification)"], text)
        self.assertEqual(check(dict(imported.definition)), [])
        self.assertIn("send_email(", text)
        self.assertIn("contoso_MixedOutlook", text)


class FidelityTest(unittest.TestCase):
    """Nothing is dropped, and runAfter is never a mix of chain() and explicit entries."""

    def base(self, actions: dict[str, Any], trigger: dict[str, Any] | None = None) -> dict[str, Any]:
        return {
            "$schema": SCHEMA,
            "contentVersion": "1.0.0.0",
            "parameters": {
                "$connections": {"defaultValue": {}, "type": "Object"},
                "$authentication": {"defaultValue": {}, "type": "SecureObject"},
            },
            "triggers": trigger
            or {
                "manual": {
                    "type": "Request",
                    "kind": "Button",
                    "inputs": {"schema": {"type": "object", "properties": {}, "required": []}},
                }
            },
            "actions": actions,
        }

    def test_unknown_action_is_kept_raw_with_a_comment(self) -> None:
        actions: dict[str, Any] = {
            "A": {"type": "Compose", "inputs": 1, "runAfter": {}},
            "B": {"type": "Mystery", "foo": [1], "runAfter": {"A": ["Succeeded"]}},
        }
        differences, unmapped, text = roundtrip(self.base(actions))
        self.assertEqual(differences, [])
        self.assertEqual(unmapped, ["B (Mystery)"])
        self.assertIn("# unmapped: Mystery", text)

    def test_extra_key_forces_a_raw_dict(self) -> None:
        action: dict[str, Any] = {"type": "Compose", "inputs": 1, "runAfter": {}, "description": "kept"}
        differences, unmapped, _ = roundtrip(self.base({"A": action}))
        self.assertEqual((differences, unmapped), ([], ["A (Compose)"]))

    def test_branching_scope_has_explicit_run_after_and_no_chain(self) -> None:
        actions: dict[str, Any] = {
            "A": {"type": "Compose", "inputs": 1, "runAfter": {}},
            "B": {"type": "Compose", "inputs": 2, "runAfter": {"A": ["Succeeded"]}},
            "C": {"type": "Compose", "inputs": 3, "runAfter": {"A": ["Succeeded"]}},
            "D": {"type": "Compose", "inputs": 4, "runAfter": {"B": ["Succeeded", "Failed"], "C": ["Succeeded"]}},
        }
        differences, unmapped, text = roundtrip(self.base(actions))
        self.assertEqual((differences, unmapped), ([], []))
        self.assertNotIn("chain(", text)

    def test_catch_pattern_roundtrips(self) -> None:
        actions: dict[str, Any] = {
            "Try": {
                "type": "Scope",
                "actions": {"X": {"type": "Compose", "inputs": 1, "runAfter": {}}},
                "runAfter": {},
            },
            "Catch": {
                "type": "Scope",
                "actions": {"Y": {"type": "Terminate", "inputs": {"runStatus": "Succeeded"}, "runAfter": {}}},
                "runAfter": {"Try": ["Failed", "TimedOut"]},
            },
        }
        differences, unmapped, _ = roundtrip(self.base(actions))
        self.assertEqual((differences, unmapped), ([], []))

    def test_connector_and_trigger_extras_are_carried(self) -> None:
        trigger = {
            "T": {
                "type": "OpenApiConnectionWebhook",
                "inputs": {
                    "host": {
                        "connectionName": "shared_x",
                        "operationId": "Op",
                        "apiId": "/providers/Microsoft.PowerApps/apis/shared_x",
                    },
                    "parameters": {"p": 1},
                    "authentication": "@parameters('$authentication')",
                },
                "metadata": {"k": "v"},
            }
        }
        action: dict[str, Any] = {
            "type": "OpenApiConnection",
            "inputs": {
                "host": {
                    "connectionName": "shared_x",
                    "operationId": "Do",
                    "apiId": "/providers/Microsoft.PowerApps/apis/shared_x",
                },
                "parameters": {"q": "@triggerOutputs()"},
                "authentication": "@parameters('$authentication')",
            },
            "runtimeConfiguration": {"secureData": {"properties": ["inputs"]}},
            "runAfter": {},
        }
        differences, unmapped, _ = roundtrip(self.base({"Do_it": action}, trigger))
        self.assertEqual((differences, unmapped), ([], []))

    def test_lost_definition_parts_are_reported(self) -> None:
        definition = self.base({})
        definition["outputs"] = {"o": 1}
        definition["parameters"]["Mine"] = {"type": "String"}
        _, unmapped, text = roundtrip(definition)
        self.assertEqual(sorted(unmapped), ["definition.outputs", "definition.parameters.Mine"])
        self.assertIn("# unmapped: definition.outputs", text)
