"""Rules: how an exported action of each type maps to a call of a flowkit helper.

A rule only proposes calls. render.py runs each proposal and keeps it only when the helper rebuilds the action
exactly, so a rule may be loose: a wrong guess falls back to a raw dict and never drops a key.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from .literal import Call


@dataclass
class Scope:
    """A nested set of actions (a loop body, a branch) that render.py renders on its own."""

    actions: dict[str, Any]


Rule = Callable[[dict[str, Any]], list[Call]]

#: Keys of an action that connector() and http() carry as `**extra` when they are not inputs.
_OWN = ("type", "inputs", "runAfter")


def extras(action: dict[str, Any], skip: tuple[str, ...] = _OWN) -> dict[str, object]:
    """The keys of `action` other than `skip`, to pass as keyword arguments (runtimeConfiguration, metadata...)."""
    return {k: v for k, v in action.items() if k not in skip}


def _simple(func: str, *keys: str) -> Rule:
    """A rule for an action whose helper takes the given `inputs` keys as positional arguments."""

    def rule(action: dict[str, Any]) -> list[Call]:
        """Proposes `func(inputs[key], ...)`."""
        return [Call(func, [action["inputs"][k] for k in keys])]

    return rule


def _compose(action: dict[str, Any]) -> list[Call]:
    """compose(value)."""
    return [Call("compose", [action["inputs"]])]


def _variable(func: str) -> Rule:
    """A rule for the variable actions that have a name and a value."""

    def rule(action: dict[str, Any]) -> list[Call]:
        """Proposes `func(name, value)`."""
        return [Call(func, [action["inputs"]["name"], action["inputs"]["value"]])]

    return rule


def _init_variable(action: dict[str, Any]) -> list[Call]:
    """init_variable(name, kind, value) for an Initialize variable action with one variable."""
    (variable,) = action["inputs"]["variables"]
    return [Call("init_variable", [variable["name"], variable["type"], variable["value"]])]


def _table(action: dict[str, Any]) -> list[Call]:
    """table(source, {header: value}, format_)."""
    inputs = action["inputs"]
    columns = {c["header"]: c["value"] for c in inputs["columns"]}
    return [Call("table", [inputs["from"], columns, inputs["format"]])]


def _foreach(action: dict[str, Any]) -> list[Call]:
    """foreach(items, actions, concurrency=...)."""
    call = Call("foreach", [action["foreach"], Scope(action["actions"])])
    repetitions = action.get("runtimeConfiguration", {}).get("concurrency", {}).get("repetitions")
    if repetitions:
        call.kwargs["concurrency"] = repetitions
    return [call]


def _condition(action: dict[str, Any]) -> list[Call]:
    """condition(expression, then, otherwise=...)."""
    call = Call("condition", [action["expression"], Scope(action["actions"])])
    if action["else"]["actions"]:
        call.kwargs["otherwise"] = Scope(action["else"]["actions"])
    return [call]


def _switch(action: dict[str, Any]) -> list[Call]:
    """switch(expression, {case value: actions}, default=...)."""
    cases = {c["case"]: Scope(c["actions"]) for c in action["cases"].values()}
    call = Call("switch", [action["expression"], cases])
    if action["default"]["actions"]:
        call.kwargs["default"] = Scope(action["default"]["actions"])
    return [call]


def _until(action: dict[str, Any]) -> list[Call]:
    """do_until(expression, actions, count, timeout)."""
    limit = action["limit"]
    return [Call("do_until", [action["expression"], Scope(action["actions"]), limit["count"], limit["timeout"]])]


def _scope(action: dict[str, Any]) -> list[Call]:
    """scope(actions)."""
    return [Call("scope", [Scope(action["actions"])])]


def _wait(action: dict[str, Any]) -> list[Call]:
    """delay(count, unit) or delay_until(timestamp)."""
    inputs = action["inputs"]
    if "interval" in inputs:
        return [Call("delay", [inputs["interval"]["count"], inputs["interval"]["unit"]])]
    return [Call("delay_until", [inputs["until"]["timestamp"]])]


def _terminate(action: dict[str, Any]) -> list[Call]:
    """terminate_succeeded(), terminate_cancelled() or terminate_failed(code, message)."""
    inputs = action["inputs"]
    status = inputs["runStatus"]
    if status == "Failed":
        return [Call("terminate_failed", [inputs["runError"]["code"], inputs["runError"]["message"]])]
    return [Call({"Succeeded": "terminate_succeeded", "Cancelled": "terminate_cancelled"}[status])]


def _http(action: dict[str, Any]) -> list[Call]:
    """http(method, uri, headers=, body=, queries=, **extra)."""
    inputs = action["inputs"]
    call = Call("http", [inputs["method"], inputs["uri"]])
    for key in ("headers", "body", "queries"):
        if key in inputs:
            call.kwargs[key] = inputs[key]
    call.kwargs.update(extras(action))
    return [call]


def _response(action: dict[str, Any]) -> list[Call]:
    """response(status_code, body=, headers=) or respond_to_powerapp(outputs, types=)."""
    inputs = action["inputs"]
    if action.get("kind") == "PowerApp":
        props = inputs["schema"]["properties"]
        call = Call("respond_to_powerapp", [inputs["body"]])
        types = {name: p["type"] for name, p in props.items() if p.get("type") != "string"}
        if types:
            call.kwargs["types"] = types
        return [call]
    call = Call("response", [inputs["statusCode"]])
    for key, name in (("body", "body"), ("headers", "headers")):
        if key in inputs:
            call.kwargs[name] = inputs[key]
    return [call]


ACTION_RULES: dict[str, Rule] = {
    "Compose": _compose,
    "Query": _simple("query", "from", "where"),
    "Select": _simple("select", "from", "select"),
    "ParseJson": _simple("parse_json", "content", "schema"),
    "Table": _table,
    "InitializeVariable": _init_variable,
    "SetVariable": _variable("set_variable"),
    "AppendToArrayVariable": _variable("append_to_array"),
    "AppendToStringVariable": _variable("append_to_string"),
    "IncrementVariable": _variable("increment_variable"),
    "DecrementVariable": _variable("decrement_variable"),
    "Foreach": _foreach,
    "If": _condition,
    "Switch": _switch,
    "Until": _until,
    "Scope": _scope,
    "Wait": _wait,
    "Terminate": _terminate,
    "Http": _http,
    "Response": _response,
}
