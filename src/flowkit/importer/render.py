"""render_flow(): the text of a flow.py for an exported definition, using flowkit's helpers wherever they fit exactly."""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any, cast

from ..build.diff import normalize
from ..types import Json
from .literal import Call, Entries, fmt
from .rules import ACTION_RULES, Rule, Scope
from .rules_connectors import CONNECTOR_ACTION_RULES, TRIGGER_RULES
from .verify import parameters, propose, run_call

_RULES: dict[str, Rule] = {**ACTION_RULES, **CONNECTOR_ACTION_RULES}
_STANDARD_PARAMETERS = ("$connections", "$authentication")
_KNOWN_KEYS = ("$schema", "contentVersion", "parameters", "triggers", "actions")


@dataclass
class Rendered:
    """The generated flow.py text, and what could not be mapped to a helper (each entry names the type)."""

    text: str
    unmapped: list[str] = field(default_factory=list[str])


@dataclass
class _Context:
    """What rendering collects: the helper names to import and the unmapped entries."""

    imports: set[str] = field(default_factory=lambda: {"Flow"})
    unmapped: list[str] = field(default_factory=list[str])


def render_flow(
    definition: Mapping[str, Json], key: str, name: str, connection_references: Mapping[str, str] | None = None
) -> Rendered:
    """
    The flow.py for `definition`. Whatever no helper rebuilds exactly is written as a raw dict with an `# unmapped:` comment.

    Actions run after each other when the whole scope is linear (rendered with chain()); any other scope gets an
    explicit runAfter on every action and no chain(), because chain() would attach later actions to the wrong one.
    """
    data: dict[str, Any] = dict(normalize(definition))
    ctx = _Context()
    lost = _lost_keys(data)
    triggers: dict[str, Any] = data.get("triggers", {})
    trigger = _trigger_node(triggers, ctx)
    actions = _scope_node(data.get("actions", {}), ctx)
    ctx.unmapped.extend(lost)
    call = Call("Flow", kwargs={"name": name, "key": key, "trigger": trigger, "actions": actions})
    if connection_references:
        call.kwargs["connection_references"] = dict(connection_references)
    notes = "".join(f"# unmapped: {item} was not imported; add it by hand.\n" for item in lost)
    body = f"{notes}flow = {fmt(call)}\n"
    names = sorted(ctx.imports)
    imports = "from flowkit import (\n" + "".join(f"    {n},\n" for n in names) + ")\n"
    text = f'"""{name}: imported from an exported flow; edit freely."""\n\n{imports}\n{body}'
    return Rendered(text, ctx.unmapped)


def _lost_keys(data: Mapping[str, Any]) -> list[str]:
    """The parts of the definition a Flow cannot hold: other parameters, outputs, static results, unknown keys."""
    lost = [f"definition.parameters.{p}" for p in data.get("parameters", {}) if p not in _STANDARD_PARAMETERS]
    return lost + [f"definition.{k}" for k in data if k not in _KNOWN_KEYS]


def _trigger_node(triggers: Mapping[str, Any], ctx: _Context) -> object:
    """The trigger argument: a helper call returning the trigger dict, or a dict of raw triggers."""
    if len(triggers) == 1:
        ((name, trigger),) = triggers.items()
        for call in propose(TRIGGER_RULES.get(trigger.get("type", "")), trigger):
            result = run_call(call)
            if result == {name: trigger}:
                ctx.imports.add(call.func)
                return call
            if result == trigger:
                ctx.imports.add(call.func)
                return Entries([(name, call, None)])
    entries = Entries()
    for name, trigger in triggers.items():
        ctx.unmapped.append(f"{name} ({trigger.get('type', '?')})")
        entries.items.append((name, trigger, f"unmapped: {trigger.get('type', '?')}"))
    return entries


def _scope_node(actions: Mapping[str, Any], ctx: _Context) -> Entries:
    """A scope's actions as a dict literal, wrapped in chain() only when the whole scope runs in a line."""
    linear = _is_linear(actions)
    entries = Entries(chained=linear and bool(actions))
    if entries.chained:
        ctx.imports.add("chain")
    for name, action in actions.items():
        node = _action_node(action, linear, ctx)
        if node is None:
            kind = action.get("type", "?")
            ctx.unmapped.append(f"{name} ({kind})")
            raw = {k: v for k, v in action.items() if not (linear and k == "runAfter")}
            entries.items.append((name, raw, f"unmapped: {kind}"))
        else:
            entries.items.append((name, node, None))
    return entries


def _is_linear(actions: Mapping[str, Any]) -> bool:
    """True when the first action has an empty runAfter and each next one runs after the one before, on success."""
    previous: str | None = None
    for name, action in actions.items():
        expected = {previous: ["Succeeded"]} if previous else {}
        if not isinstance(action, Mapping) or action.get("runAfter") != expected:  # type: ignore[reportUnknownMemberType]
            return False
        previous = name
    return True


def _action_node(action: Mapping[str, Any], linear: bool, ctx: _Context) -> Call | None:
    """The helper call that rebuilds `action` exactly, or None. Child scopes are rendered as scopes of their own."""
    target = {k: v for k, v in action.items() if not (linear and k == "runAfter")}
    for call in propose(_RULES.get(action.get("type", "")), action):
        if not linear and "runAfter" in action:
            if "after" not in parameters(call.func):
                continue
            call.kwargs["after"] = action["runAfter"]
        if run_call(call) == target:
            ctx.imports.add(call.func)
            return _lower(call, ctx)
    return None


def _lower(value: Any, ctx: _Context) -> Any:
    """`value` with each Scope replaced by its rendered scope node."""
    if isinstance(value, Scope):
        return _scope_node(value.actions, ctx)
    if isinstance(value, Call):
        return Call(
            value.func, [_lower(a, ctx) for a in value.args], {k: _lower(v, ctx) for k, v in value.kwargs.items()}
        )
    if isinstance(value, Mapping):
        return {k: _lower(v, ctx) for k, v in cast("Mapping[Any, Any]", value).items()}
    if isinstance(value, (list, tuple)):
        return [_lower(v, ctx) for v in cast("list[Any]", value)]
    return value


def folder_name(key: str) -> str:
    """A flows/<folder> name for a PascalCase key: StaleVisits -> stale-visits."""
    return re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "-", key).lower()
