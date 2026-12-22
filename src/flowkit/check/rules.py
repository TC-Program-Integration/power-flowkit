"""More check() rules: expressions that only fail when Power Automate saves or runs the flow.

Each rule comes from an error seen in the cloud: "Unable to parse template language expression"
(an unknown function or a missing parenthesis), "The template function 'items' must reference an
enclosing for each", and "Initialize variable must be at the top level".
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterator, Mapping, Sequence

from ..types import Json
from .functions import FUNCTIONS

_CALL = re.compile(r"([A-Za-z_][A-Za-z0-9_]*)\s*\(")
_STRING = re.compile(r"'(?:[^']|'')*'")
_PARAMETER_REF = re.compile(r"parameters\('((?:[^']|'')+)'\)")


def undeclared_parameters(definition: Mapping[str, Json]) -> list[str]:
    """`parameters('X')` used in the definition but not declared in its `parameters` (an environment variable left out of the flow).

    Power Automate refuses to save such a flow, and the declaration is what the solution imports.
    """
    declared = definition.get("parameters")
    names: set[str] = set(declared) if isinstance(declared, Mapping) else set()
    used = {name.replace("''", "'") for name in _PARAMETER_REF.findall(json.dumps(definition, ensure_ascii=False))}
    return [f"parameters('{name}'): not declared in the flow's parameters" for name in sorted(used - names)]


def _strings(value: Json) -> Iterator[str]:
    """Every string inside a JSON value, keys included."""
    if isinstance(value, str):
        yield value
    elif isinstance(value, Mapping):
        for key, item in value.items():
            yield key
            yield from _strings(item)
    elif isinstance(value, Sequence):
        for item in value:
            yield from _strings(item)


def expressions(value: Json) -> Iterator[str]:
    """The expressions in a JSON value: a whole "@..." string, or each @{...} inside a string."""
    for text in _strings(value):
        if text.startswith("@") and not text.startswith("@@") and not text.startswith("@{"):
            yield text[1:]
            continue
        start = text.find("@{")
        while start != -1:
            depth, end = 0, start + 1
            for end in range(start + 1, len(text)):
                depth += {"{": 1, "}": -1}.get(text[end], 0)
                if depth == 0:
                    break
            yield text[start + 2 : end]
            start = text.find("@{", end)


def expression_problems(expression: str) -> list[str]:
    """Unknown functions and unbalanced parentheses or brackets in one expression."""
    code = _STRING.sub("''", expression)
    problems: list[str] = []
    if code.count("'") % 2:
        problems.append(f"@{{{expression}}}: a quote is not closed")
    for opening, closing in ("()", "[]"):
        if code.count(opening) != code.count(closing):
            problems.append(f"@{{{expression}}}: '{opening}' and '{closing}' do not match")
    for name in _CALL.findall(code):
        # null() has its own message in check()
        if name.lower() not in FUNCTIONS and name.lower() != "null":
            problems.append(f"{name}(): not a Power Automate expression function")
    return problems


def scope_rules(path: str, actions: Mapping[str, Json], loops: Mapping[str, Json]) -> list[str]:
    """Rules about where things sit: variables initialized at the top only, items() inside its loop.

    `loops` maps each Foreach name of the whole flow to its body; `path` is the scope ("(top)" for the top).
    """
    problems: list[str] = []
    for name, action in actions.items():
        if path != "(top)" and isinstance(action, Mapping) and action.get("type") == "InitializeVariable":
            problems.append(f"{path}{name}: Initialize variable must be at the top level, not inside a scope or loop")
    if path != "(top)":
        return problems
    for loop, body in loops.items():
        inside = sum(f"items('{loop}')" in text for text in expressions(body))
        everywhere = sum(f"items('{loop}')" in text for text in expressions(dict(actions)))
        if everywhere > inside:
            problems.append(f"items('{loop}'): used outside the '{loop}' loop; save the value in a variable first")
    return problems


def duplicate_variables(actions: Mapping[str, Json]) -> list[str]:
    """Variable names initialized by more than one Initialize variable in the flow's top level.

    Power Automate refuses to save a flow that initializes the same name twice.
    """
    seen: set[str] = set()
    problems: list[str] = []
    for name, action in actions.items():
        if not isinstance(action, Mapping) or action.get("type") != "InitializeVariable":
            continue
        inputs = action.get("inputs")
        variables: Json = inputs.get("variables") if isinstance(inputs, Mapping) else None
        if isinstance(variables, str) or not isinstance(variables, Sequence):
            continue
        for variable in variables:
            variable_name = str(variable.get("name")) if isinstance(variable, Mapping) else ""
            if variable_name in seen:
                problems.append(f"{name}: variable '{variable_name}' is initialized more than once")
            seen.add(variable_name)
    return problems


def _object(value: Json) -> Mapping[str, Json]:
    """`value` if it is a JSON object, else an empty one."""
    if isinstance(value, Sequence) or not isinstance(value, Mapping):
        return {}
    return value


def recurrence_problems(definition: Mapping[str, Json]) -> list[str]:
    """A Recurrence trigger whose schedule Power Automate refuses when the flow is turned on.

    hours/minutes are allowed only on Day or Week, weekDays only on Week.
    """
    problems: list[str] = []
    for name, trigger in _object(definition.get("triggers")).items():
        body = _object(trigger)
        if body.get("type") != "Recurrence":
            continue
        recurrence = _object(body.get("recurrence"))
        frequency = recurrence.get("frequency")
        keys = set(_object(recurrence.get("schedule")))
        if keys & {"hours", "minutes"} and frequency not in ("Day", "Week"):
            problems.append(f"{name}: a schedule's hours/minutes need frequency Day or Week, not {frequency}")
        if "weekDays" in keys and frequency != "Week":
            problems.append(f"{name}: a schedule's weekDays need frequency Week, not {frequency}")
    return problems
