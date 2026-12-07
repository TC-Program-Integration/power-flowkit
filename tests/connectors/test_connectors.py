"""Tests for the connector helpers and connector triggers."""

import unittest
from typing import Any

from flowkit import (
    Flow,
    add_row,
    and_,
    chain,
    check,
    compose,
    condition,
    delete_row,
    get_manager,
    greater,
    list_rows,
    outlook_trigger,
    perform_action,
    post_teams_message,
    send_email,
    sharepoint_trigger,
    terminate_succeeded,
    update_row,
)


class ConnectorTest(unittest.TestCase):
    """The helpers build actions and triggers that pass check() and register their connections."""

    def test_flow_with_helpers_checks(self):
        flow = Flow(
            name="T",
            key="T",
            trigger=sharepoint_trigger("https://x.sharepoint.com/sites/s", "guid", "Modified"),
            actions=chain(
                {
                    "Rows": list_rows("accounts", select="name", top=5, expand="primarycontactid($select=fullname)"),
                    "Manager": get_manager("a@b.c"),
                    "Check": condition(
                        and_(greater("@length(outputs('Rows')?['body/value'])", 0)),
                        chain({"Mail": send_email("a@b.c", "S", "B"), "Post": post_teams_message("t", "c", "m")}),
                        chain({"Stop": terminate_succeeded()}),
                    ),
                    "Add": add_row("tasks", {"subject": "x"}),
                    "Update": update_row("tasks", "@outputs('Add')?['body/taskid']", {"subject": "y"}),
                    "Delete": delete_row("tasks", "id"),
                    "Run": perform_action("pidev_Do", {"Name": "n"}),
                    "Note": compose("done"),
                }
            ),
        )
        self.assertEqual(check(flow.definition()), [])
        self.assertEqual(
            set(flow.connectors()),
            {
                "shared_sharepointonline",
                "shared_commondataserviceforapps",
                "shared_office365users",
                "shared_office365",
                "shared_teams",
            },
        )

    def test_dataverse_parameters(self):
        rows: Any = list_rows("accounts", filter_="a eq 1", order_by="name", fetch_xml="<fetch/>")
        self.assertEqual(
            rows["inputs"]["parameters"],
            {"entityName": "accounts", "$filter": "a eq 1", "$orderby": "name", "fetchXml": "<fetch/>"},
        )
        updated: Any = update_row("tasks", "id", {"subject": "y"})
        self.assertEqual(updated["inputs"]["host"]["operationId"], "UpdateOnlyRecord")
        added: Any = add_row("tasks", {"subject": "x"})
        self.assertEqual(added["inputs"]["parameters"], {"entityName": "tasks", "item/subject": "x"})

    def test_outlook_trigger(self):
        trigger: Any = outlook_trigger("Inbox", with_attachment=True)["When_a_new_email_arrives"]
        self.assertEqual(trigger["inputs"]["host"]["operationId"], "OnNewEmailV3")
        self.assertTrue(trigger["inputs"]["parameters"]["fetchOnlyWithAttachment"])
