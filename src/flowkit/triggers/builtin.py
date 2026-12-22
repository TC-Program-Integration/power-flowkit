"""Built-in triggers: a schedule, a manual button and a web request."""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from ..types import Action, Actions, Json


def recurrence(
    frequency: str = "Hour",
    interval: int = 1,
    time_zone: str = "Eastern Standard Time",
    hours: list[int] | None = None,
    minutes: list[int] | None = None,
    week_days: list[str] | None = None,
) -> Actions:
    """A schedule trigger that fires every `interval` units of `frequency`.

    frequency: Minute, Hour, Day, Week, Month. hours/minutes pin the time for Day or Week;
    week_days (["Monday", ...]) picks the days for Week. Power Automate refuses a schedule on any other
    frequency (InvalidWorkflowTriggerRecurrenceSchedule when the flow is turned on), so this raises ValueError.
    """
    if (hours or minutes) and frequency not in ("Day", "Week"):
        raise ValueError(f"recurrence: hours/minutes need frequency Day or Week, not {frequency}")
    if week_days and frequency != "Week":
        raise ValueError(f"recurrence: week_days need frequency Week, not {frequency}")
    rec: Action = {"frequency": frequency, "interval": interval, "timeZone": time_zone}
    schedule: Action = {}
    for key, values in (("hours", hours), ("minutes", minutes)):
        if values:
            schedule[key] = values
    if week_days:
        schedule["weekDays"] = week_days
    if schedule:
        rec["schedule"] = schedule
    return {"Recurrence": {"type": "Recurrence", "recurrence": rec}}


def manual_trigger(inputs: Mapping[str, str] | None = None) -> Actions:
    """Instant flow started by hand (or from a model-driven app). inputs: {"name": "string"|"number"|"boolean"}."""
    properties: Action = {
        name: {"title": name, "type": kind, "x-ms-content-hint": "TEXT", "x-ms-dynamically-added": True}
        for name, kind in (inputs or {}).items()
    }
    return {
        "manual": {
            "type": "Request",
            "kind": "Button",
            "inputs": {"schema": {"type": "object", "properties": properties, "required": list(properties)}},
        }
    }


def power_apps_trigger(inputs: Sequence[str] = ()) -> Actions:
    """When Power Apps calls a flow (V2): the flow is started from a Power Apps button or formula.

    `inputs` names the text inputs the app passes in. The designer stores them under the keys text, text_1, text_2...
    with the name as title; every input is required. Answer the app with respond_to_powerapp().
    """
    keys = ["text" if n == 0 else f"text_{n}" for n in range(len(inputs))]
    properties: Action = {
        key: {
            "title": name,
            "type": "string",
            "x-ms-dynamically-added": True,
            "description": "Please enter your input",
            "x-ms-content-hint": "TEXT",
        }
        for key, name in zip(keys, inputs, strict=True)
    }
    schema: Action = {"type": "object", "properties": properties, "required": keys}
    return {"manual": {"type": "Request", "kind": "PowerAppV2", "inputs": {"schema": schema}}}


def http_request_trigger(schema: Mapping[str, Json] | None = None, method: str = "POST") -> Actions:
    """When an HTTP request is received: the flow gets a web address, and runs when it is called.

    `schema` is a JSON schema of the request body. Premium. Answer with response() in the flow.
    The address is created when the flow is saved: read it in the designer, and treat it as a secret.
    """
    inputs: Action = {"method": method}
    if schema is not None:
        inputs["schema"] = schema
    return {"manual": {"type": "Request", "kind": "Http", "inputs": inputs}}
