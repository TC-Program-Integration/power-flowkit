"""Tests for run options and the terminate statuses."""

import unittest
from typing import Any

from flowkit import (
    send_email,
    sharepoint_trigger,
    terminate_cancelled,
    terminate_succeeded,
    with_options,
)


class OptionsTest(unittest.TestCase):
    """with_options and trigger_options add run options without losing what is there."""

    def test_action_options(self):
        action: Any = with_options(
            send_email("a@b.c", "S", "B"), retries=3, timeout="PT5M", secure=True, tracked={"to": "@x"}
        )
        self.assertEqual(action["inputs"]["retryPolicy"], {"type": "fixed", "count": 3, "interval": "PT20S"})
        self.assertEqual(action["limit"], {"timeout": "PT5M"})
        self.assertEqual(action["runtimeConfiguration"]["secureData"]["properties"], ["inputs", "outputs"])
        self.assertEqual(action["trackedProperties"], {"to": "@x"})

    def test_zero_retries_turns_retry_off(self):
        action: Any = with_options(send_email("a@b.c", "S", "B"), retries=0)
        self.assertEqual(action["inputs"]["retryPolicy"], {"type": "none"})

    def test_options_keep_existing_runtime_configuration(self):
        action: Any = with_options(sharepoint_trigger("s", "l")["When_an_item_changes"], secure=True)
        self.assertIn("secureData", action["runtimeConfiguration"])

    def test_terminate_statuses(self):
        self.assertEqual(terminate_succeeded()["inputs"], {"runStatus": "Succeeded"})
        self.assertEqual(terminate_cancelled({"A": ["Failed"]})["runAfter"], {"A": ["Failed"]})
