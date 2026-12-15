"""Connectors: the generic action, and one module each for Dataverse, SharePoint, Outlook, Teams, Users, Approvals, Excel and Planner.

Choice values (the numbers behind choice labels, looked up at run time) live here too: they read the stringmap table.
"""

from .approvals import create_approval, start_and_wait_for_approval, wait_for_approval
from .base import CONNECTORS, connector
from .choices import (
    ChoiceColumn,
    choice_lookup,
    choice_value,
    choice_value_expr,
    choice_value_text,
    require_choice_values,
)
from .dataverse import add_row, dataverse, dataverse_trigger, delete_row, list_rows, perform_action, update_row
from .excel import excel_add_row, excel_rows
from .outlook import outlook_trigger, send_email
from .planner import create_planner_task
from .sharepoint import sharepoint_items, sharepoint_trigger
from .teams import post_teams_message
from .users import get_manager, get_user

__all__ = [
    "CONNECTORS",
    "ChoiceColumn",
    "add_row",
    "choice_lookup",
    "choice_value",
    "choice_value_expr",
    "choice_value_text",
    "connector",
    "create_approval",
    "create_planner_task",
    "dataverse",
    "dataverse_trigger",
    "delete_row",
    "excel_add_row",
    "excel_rows",
    "get_manager",
    "get_user",
    "list_rows",
    "outlook_trigger",
    "perform_action",
    "post_teams_message",
    "require_choice_values",
    "send_email",
    "sharepoint_items",
    "sharepoint_trigger",
    "start_and_wait_for_approval",
    "update_row",
    "wait_for_approval",
]
