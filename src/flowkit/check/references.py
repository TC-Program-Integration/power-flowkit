"""The reference rule of check(): an action may read only the actions that run before it.

outputs(), body(), actions() and result() name an action. Power Automate refuses to save a flow whose action
reads an action that is not on its runAfter path ("cannot reference action ... must either be in 'runAfter'
path"). An action runs after its runAfter ancestors and everything nested in them; a nested action also runs
after what runs before its container. Triggers run first and are always allowed.
"""

from __future__ import annotations

import re
from collections.abc import Iterator, Mapping

from ..types import Json
from .rules import expressions

_REFERENCE = re.compile(r"\b(?:outputs|body|actions|result)\('([^']+)'\)")
"""An action reference inside an expression: the action's name, between the single quotes."""

_OWN_LEFT_OUT = frozenset({"actions", "else", "default", "cases", "runAfter"})
"""The keys of an action that hold nested blocks (checked as their own actions) or its runAfter."""


def _as_map(value: Json) -> Mapping[str, Json]:
    """`value` if it is a JSON object, else an empty one."""
    return value if isinstance(value, Mapping) else {}


def _blocks(action: Mapping[str, Json]) -> Iterator[tuple[str, Mapping[str, Json]]]:
    """(path segment, actions) for each block nested in `action`: its actions, else, default and each case.

    The segment is what check() appends to the action's path: "" for the actions, "else/", "default/", "<case>/".
    """
    if "actions" in action:
        yield "", _as_map(action["actions"])
    if "else" in action:
        yield "else/", _as_map(_as_map(action["else"]).get("actions"))
    if "default" in action:
        yield "default/", _as_map(_as_map(action["default"]).get("actions"))
    for case_name, case in _as_map(action.get("cases")).items():
        yield f"{case_name}/", _as_map(_as_map(case).get("actions"))


def _all_names(block: Mapping[str, Json]) -> set[str]:
    """The names of the actions of `block` and of every action nested in them, at any depth."""
    names = set(block)
    for action in block.values():
        names |= _nested_names(_as_map(action))
    return names


def _nested_names(action: Mapping[str, Json]) -> set[str]:
    """The names of every action nested in `action`, at any depth."""
    names: set[str] = set()
    for _, block in _blocks(action):
        names |= _all_names(block)
    return names


def _before(name: str, block: Mapping[str, Json]) -> set[str]:
    """The names that run before action `name` of `block`: its runAfter ancestors and everything nested in them."""
    ancestors: set[str] = set()
    pending = [name]
    while pending:
        current = pending.pop()
        for target in _as_map(_as_map(block.get(current)).get("runAfter")):
            if target in block and target not in ancestors:
                ancestors.add(target)
                pending.append(target)
    names: set[str] = set()
    for ancestor in ancestors:
        names.add(ancestor)
        names |= _nested_names(_as_map(block[ancestor]))
    return names


def _references(action: Mapping[str, Json]) -> list[str]:
    """The names of the actions `action` reads in its own expressions (not in the blocks nested in it)."""
    own: dict[str, Json] = {key: value for key, value in action.items() if key not in _OWN_LEFT_OUT}
    case_values: list[Json] = [_as_map(case).get("case") for case in _as_map(action.get("cases")).values()]
    names: list[str] = []
    for text in [*expressions(own), *expressions(case_values)]:
        names.extend(_REFERENCE.findall(text))
    return names


def _check_block(
    block: Mapping[str, Json], prefix: str, outer: frozenset[str], known: set[str], problems: list[str]
) -> None:
    """Adds a problem for each read in `block` of a known action that does not run before the reading action.

    `outer` holds the names that run before the container of `block`; they are visible to every action in it.
    """
    for name, action in block.items():
        body = _as_map(action)
        visible = frozenset(_before(name, block)) | outer
        for target in _references(body):
            if target in known and target not in visible:
                problems.append(
                    f'{prefix}{name} reads "{target}", which does not run before it (add it to the runAfter path).'
                )
        for segment, nested in _blocks(body):
            _check_block(nested, f"{prefix}{name}/{segment}", visible, known, problems)


def reference_problems(definition: Mapping[str, Json]) -> list[str]:
    """The reads of an action that name an action of the flow which does not run before it.

    A name the flow does not have at all is left to check()'s unknown-name rule, so it is reported once.
    """
    top = _as_map(definition.get("actions"))
    triggers = frozenset(_as_map(definition.get("triggers")))
    known = _all_names(top) | set(triggers)
    problems: list[str] = []
    _check_block(top, "", triggers, known, problems)
    return sorted(set(problems))
