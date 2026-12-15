"""Rules for connector actions and for triggers (see rules.py)."""

from __future__ import annotations

import re
from typing import Any

from .literal import Call
from .rules import Rule, extras

_EMAIL = ("emailMessage/To", "emailMessage/Subject", "emailMessage/Body")


def connector_rule(action: dict[str, Any]) -> list[Call]:
    """Proposals for an OpenApiConnection: a specific helper when one fits, then the generic connector()."""
    host, params = action["inputs"]["host"], action["inputs"]["parameters"]
    connection, operation = host["connectionName"], host["operationId"]
    try:
        found = _specific(connection, operation, params, action)
    except (KeyError, TypeError, AttributeError):
        found = []  # a helper whose parameters are not all there: the generic connector() below still applies
    generic = Call("connector", [connection, operation, params])
    generic.kwargs.update(_host_kwargs(action))
    generic.kwargs.update(extras(action))
    return [*found, generic]


def _specific(connection: str, operation: str, params: dict[str, Any], action: dict[str, Any]) -> list[Call]:
    """Proposals of the helpers made for one operation (Dataverse, Outlook, Teams, Users, SharePoint, Approvals, Excel)."""
    found: list[Call] = []
    if connection == "shared_commondataserviceforapps":
        found.append(Call("dataverse", [operation, params]))
    elif operation == "SendEmailV2":
        call = Call("send_email", [params[k] for k in _EMAIL])
        call.kwargs["importance"] = params["emailMessage/Importance"]
        found.append(call)
    elif operation == "PostMessageToConversation":
        found.append(
            Call(
                "post_teams_message",
                [params["body/recipient/groupId"], params["body/recipient/channelId"], params["body/messageBody"]],
            )
        )
    elif operation in ("UserProfile_V2", "Manager_V2"):
        found.append(Call("get_user" if operation == "UserProfile_V2" else "get_manager", [params["id"]]))
    elif operation == "GetItems" and connection == "shared_sharepointonline":
        call = Call("sharepoint_items", [params["dataset"], params["table"]])
        call.kwargs["minimum_items"] = action["runtimeConfiguration"]["paginationPolicy"]["minimumItemCount"]
        found.append(call)
    found.extend(_verified_connectors(operation, params))
    return found


def _host_kwargs(action: dict[str, Any]) -> dict[str, object]:
    """The api_id and authentication keywords of connector() when the export differs from its defaults."""
    inputs: dict[str, Any] = action["inputs"]
    found: dict[str, object] = {}
    if inputs["host"].get("apiId") != f"/providers/Microsoft.PowerApps/apis/{inputs['host']['connectionName']}":
        found["api_id"] = inputs["host"]["apiId"]
    if inputs.get("authentication") != "@parameters('$authentication')":
        found["authentication"] = inputs.get("authentication")
    return found


def _verified_connectors(operation: str, params: dict[str, Any]) -> list[Call]:
    """Proposals for the Approvals and Excel operations that have a helper."""
    if operation == "StartAndWaitForAnApproval":
        call = Call("start_and_wait_for_approval", [params["title"], params["assignedTo"]])
        call.kwargs.update(
            {k: params[s] for k, s in (("details", "details"), ("item_link", "itemLink")) if s in params}
        )
        return [call.__class__(call.func, call.args, {"approval_type": params["approvalType"], **call.kwargs})]
    if operation == "CreateAnApproval":
        pre = "ApprovalCreationInput/"
        call = Call("create_approval", [params[pre + "title"], params[pre + "assignedTo"]])
        call.kwargs["approval_type"] = params["approvalType"]
        names = (("details", "details"), ("item_link", "itemLink"), ("item_link_description", "itemLinkDescription"))
        call.kwargs.update({k: params[pre + s] for k, s in names if pre + s in params})
        if pre + "responseOptions" in params:
            call.kwargs["response_options"] = params[pre + "responseOptions"]
        return [call]
    if operation == "WaitForAnApproval":
        name = re.fullmatch(r"@body\(.(.+).\)\?\[.name.\]", params["approvalName"])
        return [Call("wait_for_approval", [name.group(1)])] if name else []
    if operation == "GetItems" and "drive" in params:
        call = Call("excel_rows", [params["source"], params["drive"], params["file"], params["table"]])
        call.kwargs.update({k: params[s] for k, s in (("filter_", "$filter"), ("top", "$top")) if s in params})
        return [call]
    if operation == "CreateTask_V3":
        keys = ("body/groupId", "body/planId", "body/title")
        return [Call("create_planner_task", [params[k] for k in keys])]
    if operation == "AddRowV2":
        keys = ("source", "drive", "file", "table", "item")
        return [Call("excel_add_row", [params[k] for k in keys])]
    return []


def _recurrence(trigger: dict[str, Any]) -> list[Call]:
    """recurrence(frequency, interval, time_zone, hours=, minutes=, week_days=)."""
    rec = trigger["recurrence"]
    call = Call("recurrence", [rec["frequency"], rec["interval"], rec["timeZone"]])
    schedule = rec.get("schedule", {})
    for key, name in (("hours", "hours"), ("minutes", "minutes"), ("weekDays", "week_days")):
        if key in schedule:
            call.kwargs[name] = schedule[key]
    return [call]


def _request(trigger: dict[str, Any]) -> list[Call]:
    """manual_trigger for a button, power_apps_trigger for Power Apps, http_request_trigger for a web request."""
    inputs = trigger["inputs"]
    if trigger.get("kind") == "PowerAppV2":
        return [Call("power_apps_trigger", [[p["title"] for p in inputs["schema"]["properties"].values()]])]
    if trigger.get("kind") == "Button":
        properties = inputs["schema"]["properties"]
        return [Call("manual_trigger", [{name: p["type"] for name, p in properties.items()}] if properties else [])]
    call = Call("http_request_trigger")
    if "schema" in inputs:
        call.args.append(inputs["schema"])
    if inputs.get("method", "POST") != "POST":
        call.kwargs["method"] = inputs["method"]
    return [call]


def _connector_trigger(trigger: dict[str, Any]) -> list[Call]:
    """connector(...) for a connector trigger; its type (OpenApiConnectionWebhook) is carried as an extra key."""
    host = trigger["inputs"]["host"]
    call = Call("connector", [host["connectionName"], host["operationId"], trigger["inputs"]["parameters"]])
    call.kwargs.update(_host_kwargs(trigger))
    call.kwargs.update(extras(trigger, ("inputs", "runAfter")))
    if call.kwargs.get("type") == "OpenApiConnection":
        del call.kwargs["type"]
    return [call]


CONNECTOR_ACTION_RULES: dict[str, Rule] = {"OpenApiConnection": connector_rule}

TRIGGER_RULES: dict[str, Rule] = {
    "Recurrence": _recurrence,
    "Request": _request,
    "OpenApiConnection": _connector_trigger,
    "OpenApiConnectionWebhook": _connector_trigger,
}
