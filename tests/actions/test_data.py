"""Tests for data and web actions: parse JSON, tables, HTTP and the responses."""

import unittest
from typing import Any

from flowkit import (
    http,
    http_request_trigger,
    parse_json,
    respond_to_powerapp,
    response,
    table,
)
from tests.helpers import get


class DataActionsTest(unittest.TestCase):
    """The data actions and the HTTP trigger and response."""

    def test_parse_json_and_table(self):
        self.assertEqual(
            get(parse_json("@x", {"type": "object"}), "inputs"), {"content": "@x", "schema": {"type": "object"}}
        )
        block = table("@y", {"Topic": "@item()?['t']"})
        self.assertEqual(get(block, "inputs", "columns"), [{"header": "Topic", "value": "@item()?['t']"}])
        self.assertEqual(get(block, "inputs", "format"), "HTML")

    def test_http_leaves_out_what_is_not_given(self):
        self.assertEqual(
            get(http("GET", "https://example.org"), "inputs"), {"method": "GET", "uri": "https://example.org"}
        )
        self.assertEqual(get(http("POST", "https://example.org", body={"a": 1}), "inputs", "body"), {"a": 1})

    def test_request_trigger_and_response(self):
        trigger = get(http_request_trigger({"type": "object"}), "manual")
        self.assertEqual((get(trigger, "type"), get(trigger, "kind")), ("Request", "Http"))
        self.assertEqual(get(response(202, {"ok": True}), "inputs"), {"statusCode": 202, "body": {"ok": True}})


class RespondTest(unittest.TestCase):
    """respond_to_powerapp builds the body and a schema with one typed property per output."""

    def test_outputs_and_schema(self):
        action: Any = respond_to_powerapp({"count": "@length(x)", "name": "n"}, {"count": "number"})
        self.assertEqual((action["type"], action["kind"]), ("Response", "PowerApp"))
        self.assertEqual(action["inputs"]["body"], {"count": "@length(x)", "name": "n"})
        properties = action["inputs"]["schema"]["properties"]
        self.assertEqual((properties["count"]["type"], properties["name"]["type"]), ("number", "string"))
