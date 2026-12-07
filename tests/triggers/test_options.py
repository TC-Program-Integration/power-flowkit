"""Tests for trigger options."""

import unittest
from typing import Any

from flowkit import (
    sharepoint_trigger,
    trigger_options,
)


class TriggerOptionsTest(unittest.TestCase):
    """trigger_options adds conditions, splitOn and concurrency to a trigger."""

    def test_trigger_options(self):
        trigger: Any = trigger_options(
            sharepoint_trigger("s", "l"), conditions=["@greater(1, 0)"], split_on="@x", concurrency=1
        )
        body = trigger["When_an_item_changes"]
        self.assertEqual(body["conditions"], [{"expression": "@greater(1, 0)"}])
        self.assertEqual(body["splitOn"], "@x")
        self.assertEqual(body["runtimeConfiguration"], {"concurrency": {"runs": 1}})
