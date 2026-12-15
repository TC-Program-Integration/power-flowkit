"""Rules for connector actions and for triggers (see rules.py)."""

from __future__ import annotations

from typing import Any

from .literal import Call
from .rules import Rule, extras

_EMAIL = ("emailMessage/To", "emailMessage/Subject", "emailMessage/Body")


def connector_rule(action: dict[str, Any]) -> list[Call]:
    """Proposals for an OpenApiConnection: a specific helper when one fits, then the generic connector()."""
    host, params = action["inputs"]["host"], action["inputs"]["parameters"]
    connection, operation = host["connectionName"], host["operationId"]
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
    generic = Call("connector", [connection, operation, params])
    generic.kwargs.update(extras(action))
    return [*found, generic]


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
    """manual_trigger(inputs) for a button, http_request_trigger(schema, method) for a web request."""
    inputs = trigger["inputs"]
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
