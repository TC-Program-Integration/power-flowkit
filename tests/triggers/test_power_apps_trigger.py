"""power_apps_trigger(): the shape the designer and real exports use for "When Power Apps calls a flow (V2)"."""

from __future__ import annotations

import unittest

from flowkit import Flow, chain, check, compose, power_apps_trigger, respond_to_powerapp
from flowkit.importer import render_flow
from tests.helpers import get


class PowerAppsTriggerTest(unittest.TestCase):
    """The trigger and its import."""

    def test_no_inputs(self) -> None:
        self.assertEqual(
            power_apps_trigger(),
            {
                "manual": {
                    "type": "Request",
                    "kind": "PowerAppV2",
                    "inputs": {"schema": {"type": "object", "properties": {}, "required": []}},
                }
            },
        )

    def test_inputs_use_text_keys_and_titles(self) -> None:
        trigger = get(power_apps_trigger(["reportName", "endDate"]), "manual", "inputs", "schema")
        self.assertEqual(list(trigger["properties"]), ["text", "text_1"])
        self.assertEqual(trigger["properties"]["text_1"]["title"], "endDate")
        self.assertEqual(trigger["properties"]["text"]["x-ms-content-hint"], "TEXT")
        self.assertEqual(trigger["required"], ["text", "text_1"])

    def test_flow_checks_clean(self) -> None:
        actions = chain({"Say": compose("hi"), "Answer": respond_to_powerapp({"result": "@outputs('Say')"})})
        flow = Flow(name="T", key="T", trigger=power_apps_trigger(["a"]), actions=actions)
        self.assertEqual(check(flow.definition()), [])

    def test_import_uses_the_helper(self) -> None:
        flow = Flow(name="T", key="T", trigger=power_apps_trigger(["a", "b"]), actions=chain({"Say": compose("hi")}))
        rendered = render_flow(flow.definition(), "T", "T")
        self.assertEqual(rendered.unmapped, [])
        self.assertIn("power_apps_trigger(", rendered.text)
