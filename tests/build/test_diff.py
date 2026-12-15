"""diff_definitions(): identical flows, changed values, added and removed actions, and what is ignored."""

from __future__ import annotations

import copy
import json
import unittest
from typing import Any

from flowkit.build.deployed import definition_of
from flowkit.build.diff import diff_definitions
from tests.helpers import load_example


def definition() -> dict[str, Any]:
    """A fresh JSON copy of the stale-visits definition."""
    return json.loads(json.dumps(load_example("stale-visits").definition()))


class DiffTest(unittest.TestCase):
    """Drift detection between a built and a deployed definition."""

    def test_identical(self) -> None:
        self.assertEqual(diff_definitions(definition(), definition()), [])

    def test_key_order_is_ignored(self) -> None:
        built = definition()
        reordered = {key: built[key] for key in reversed(list(built))}
        self.assertEqual(diff_definitions(built, reordered), [])

    def test_changed_value_is_path_qualified(self) -> None:
        built, deployed = definition(), definition()
        name = next(iter(deployed["actions"]))
        deployed["actions"][name]["type"] = "Changed"
        self.assertEqual(diff_definitions(built, deployed), [f"actions.{name}.type: {built['actions'][name]['type']!r} -> 'Changed'"])

    def test_added_and_removed_actions(self) -> None:
        built, deployed = definition(), definition()
        name = next(iter(deployed["actions"]))
        deployed["actions"]["Extra"] = {"type": "Compose", "inputs": 1}
        del deployed["actions"][name]
        found = diff_definitions(built, deployed)
        self.assertIn("actions.Extra: added", found)
        self.assertIn(f"actions.{name}: removed", found)

    def test_list_length_differences(self) -> None:
        self.assertEqual(diff_definitions({"a": [1, 2]}, {"a": [1]}), ["a[1]: removed"])
        self.assertEqual(diff_definitions({"a": [1]}, {"a": [1, 2]}), ["a[1]: added"])

    def test_type_change_is_a_difference(self) -> None:
        self.assertEqual(diff_definitions({"a": 1}, {"a": True}), ["a: 1 -> True"])

    def test_designer_additions_are_ignored(self) -> None:
        built, deployed = definition(), copy.deepcopy(definition())
        name = next(iter(deployed["actions"]))
        deployed["actions"][name]["metadata"] = {"operationMetadataId": "00000000-0000-0000-0000-000000000000"}
        deployed["parameters"]["$connections"]["defaultValue"] = {"shared_x": {"connectionName": "x"}}
        self.assertEqual(diff_definitions(built, deployed), [])

    def test_other_metadata_is_kept(self) -> None:
        deployed = {"actions": {"A": {"metadata": {"operationMetadataId": "x", "note": "n"}}}}
        self.assertEqual(diff_definitions({"actions": {"A": {}}}, deployed), ["actions.A.metadata: added"])

    def test_definition_of_accepts_flow_json_and_bare_definition(self) -> None:
        flow = load_example("stale-visits")
        self.assertEqual(definition_of(flow.to_json("test")), flow.definition())
        self.assertEqual(definition_of(flow.definition()), flow.definition())
        with self.assertRaises(ValueError):
            definition_of({"nothing": 1})
