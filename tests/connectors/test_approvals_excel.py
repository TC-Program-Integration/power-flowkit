"""Approvals, Excel and Planner: operation ids and parameters as seen in real flow exports, and the importer's use of them."""

from __future__ import annotations

import unittest
from typing import Any

from flowkit import (
    Flow,
    chain,
    check,
    create_approval,
    create_planner_task,
    excel_add_row,
    excel_rows,
    manual_trigger,
    start_and_wait_for_approval,
    wait_for_approval,
)
from flowkit.importer import render_flow
from tests.helpers import get


class ApprovalsTest(unittest.TestCase):
    """The approval actions."""

    def test_start_and_wait(self) -> None:
        action = start_and_wait_for_approval(
            "Access", "a@example.com", details="why", item_link="https://example.com/1"
        )
        self.assertEqual(get(action, "inputs", "host", "operationId"), "StartAndWaitForAnApproval")
        self.assertEqual(
            get(action, "inputs", "parameters"),
            {
                "approvalType": "Basic",
                "title": "Access",
                "assignedTo": "a@example.com",
                "details": "why",
                "itemLink": "https://example.com/1",
            },
        )

    def test_create_then_wait(self) -> None:
        create = create_approval(
            "T", "a@example.com", approval_type="CustomResponse", response_options=["Approve", "Reject"]
        )
        parameters = get(create, "inputs", "parameters")
        self.assertEqual(get(create, "inputs", "host", "operationId"), "CreateAnApproval")
        self.assertEqual(parameters["ApprovalCreationInput/responseOptions"], ["Approve", "Reject"])
        wait = wait_for_approval("Create_Approval")
        self.assertEqual(get(wait, "inputs", "host", "operationId"), "WaitForAnApproval")
        self.assertEqual(get(wait, "inputs", "parameters", "approvalName"), "@body('Create_Approval')?['name']")


class ExcelTest(unittest.TestCase):
    """The Excel actions."""

    def test_rows_and_add_row(self) -> None:
        rows = excel_rows("me", "d", "f", "Table1", filter_="Status ne 'Sent'", top=50)
        self.assertEqual(get(rows, "inputs", "host", "operationId"), "GetItems")
        self.assertEqual(get(rows, "inputs", "parameters", "$top"), 50)
        add = excel_add_row("me", "d", "f", "Table1", {"Name": "x"})
        self.assertEqual(get(add, "inputs", "host", "operationId"), "AddRowV2")
        self.assertEqual(get(add, "inputs", "parameters", "item"), {"Name": "x"})

    def test_flow_checks_clean_and_registers_connections(self) -> None:
        actions: dict[str, Any] = {
            "Create_Approval": create_approval("T", "a@example.com"),
            "Wait": wait_for_approval("Create_Approval"),
            "Rows": excel_rows("me", "d", "f", "Table1"),
        }
        flow = Flow(name="T", key="T", trigger=manual_trigger(), actions=chain(actions))
        self.assertEqual(check(flow.definition()), [])
        self.assertEqual(flow.connectors(), ["shared_approvals", "shared_excelonlinebusiness"])
        self.assertIn("contosoTApprovals", flow.connection_reference("contoso", "shared_approvals").replace("_", ""))
        self.assertTrue(flow.connection_reference("contoso", "shared_excelonlinebusiness").endswith("Excel"))


class PlannerTest(unittest.TestCase):
    """The Planner action."""

    def test_create_task(self) -> None:
        action = create_planner_task("g", "p", "Do it")
        self.assertEqual(get(action, "inputs", "host", "operationId"), "CreateTask_V3")
        self.assertEqual(
            get(action, "inputs", "parameters"), {"body/groupId": "g", "body/planId": "p", "body/title": "Do it"}
        )
        flow = Flow(name="T", key="T", trigger=manual_trigger(), actions=chain({"Task": action}))
        self.assertEqual(check(flow.definition()), [])
        self.assertTrue(flow.connection_reference("contoso", "shared_planner").endswith("Planner"))


class ImporterTest(unittest.TestCase):
    """Designer-shaped actions import into these helpers, not into raw dicts."""

    def test_roundtrip_uses_the_helpers(self) -> None:
        flow = Flow(
            name="T",
            key="T",
            trigger=manual_trigger(),
            actions=chain(
                {
                    "A": start_and_wait_for_approval("t", "a@example.com", details="d"),
                    "B": create_approval("t", "a@example.com", item_link="https://example.com"),
                    "C": wait_for_approval("B"),
                    "D": excel_rows("me", "d", "f", "T1", top=5),
                    "E": excel_add_row("me", "d", "f", "T1", {"k": "v"}),
                    "F": create_planner_task("g", "p", "t"),
                }
            ),
        )
        rendered = render_flow(flow.definition(), "T", "T")
        self.assertEqual(rendered.unmapped, [])
        for name in (
            "start_and_wait_for_approval(",
            "create_approval(",
            "wait_for_approval(",
            "excel_rows(",
            "excel_add_row(",
        ):
            self.assertIn(name, rendered.text)
