"""Variable actions: initialize, set, append, increment, decrement."""

from __future__ import annotations

from ..types import Action, Json, RunAfter
from .ordering import with_after


def init_variable(name: str, kind: str = "array", value: Json = None, after: RunAfter | None = None) -> Action:
    """Initialize variable `name` of type `kind` (array, string, integer, float, boolean, object).

    Power Automate only allows this at the top level of the flow, never inside a loop or an If.
    `value` defaults to an empty one of that type.
    """
    defaults: dict[str, Json] = {"array": [], "string": "", "integer": 0, "float": 0, "boolean": False, "object": {}}
    default = defaults[kind]
    return with_after(
        {
            "type": "InitializeVariable",
            "inputs": {"variables": [{"name": name, "type": kind, "value": default if value is None else value}]},
        },
        after,
    )


def set_variable(name: str, value: Json, after: RunAfter | None = None) -> Action:
    """Replaces the value of variable `name` (initialize it first with init_variable)."""
    return with_after({"type": "SetVariable", "inputs": {"name": name, "value": value}}, after)


def append_to_array(name: str, value: Json, after: RunAfter | None = None) -> Action:
    """Adds `value` to the array variable `name` (initialize it first with init_variable)."""
    return with_after({"type": "AppendToArrayVariable", "inputs": {"name": name, "value": value}}, after)


def increment_variable(name: str, value: Json = 1, after: RunAfter | None = None) -> Action:
    """Adds `value` (default 1) to the integer or float variable `name`."""
    return with_after({"type": "IncrementVariable", "inputs": {"name": name, "value": value}}, after)


def decrement_variable(name: str, value: Json = 1, after: RunAfter | None = None) -> Action:
    """Subtracts `value` (default 1) from the integer or float variable `name`."""
    return with_after({"type": "DecrementVariable", "inputs": {"name": name, "value": value}}, after)


def append_to_string(name: str, value: Json, after: RunAfter | None = None) -> Action:
    """Adds `value` to the end of the string variable `name`."""
    return with_after({"type": "AppendToStringVariable", "inputs": {"name": name, "value": value}}, after)
