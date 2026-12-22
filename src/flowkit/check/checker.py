"""check(): the mistakes the designer would only show at save or run time."""

from __future__ import annotations

import json
import re
from collections.abc import Iterator, Mapping, Sequence

from ..types import Json
from .references import reference_problems
from .rules import (
    duplicate_variables,
    expression_problems,
    expressions,
    recurrence_problems,
    scope_rules,
    undeclared_parameters,
)
from .schemas import schema_problems
from .secrets import secret_problems


class FlowCheckError(Exception):
    """Raised by Solution.build() when check() finds problems; the message lists them, one per line."""


def _map(value: Json) -> Mapping[str, Json]:
    """`value` if it is a JSON object, else an empty one."""
    if isinstance(value, Sequence) or not isinstance(value, Mapping):
        return {}
    return value


def _seq(value: Json) -> Sequence[Json]:
    """`value` if it is a JSON array, else an empty one."""
    if isinstance(value, (str, Mapping)) or not isinstance(value, Sequence):
        return []
    return value


def _scopes(actions: Mapping[str, Json], path: str = "") -> Iterator[tuple[str, Mapping[str, Json]]]:
    """Yields (path, actions) for every scope: top level, loop and Scope bodies, If branches, Switch cases."""
    yield path or "(top)", actions
    for name, action in actions.items():
        body = _map(action)
        if "actions" in body:
            yield from _scopes(_map(body["actions"]), f"{path}{name}/")
        if "else" in body:
            yield from _scopes(_map(_map(body["else"]).get("actions")), f"{path}{name}/else/")
        if "default" in body:
            yield from _scopes(_map(_map(body["default"]).get("actions")), f"{path}{name}/default/")
        for case_name, case in _map(body.get("cases")).items():
            yield from _scopes(_map(_map(case).get("actions")), f"{path}{name}/{case_name}/")


def check(definition: Mapping[str, Json], schema: Mapping[str, Json] | None = None) -> list[str]:
    """List the problems the designer would only show at save or run time.

    They are: runAfter naming an action outside its scope, outputs()/body()/items() naming an action
    that does not exist, variables() naming an uninitialized variable, variables() inside a
    Terminate (which cannot evaluate it), null() (write null), a scope where no action starts (a runAfter loop),
    a Recurrence schedule on a frequency that refuses it,
    plus the rules in rules.py: unknown functions, unbalanced expressions, Initialize variable inside a scope,
    items() outside its loop, a variable initialized twice, a parameters('X') that is not declared, and an
    action that reads (outputs(), body(), actions(), result()) an action that does not run before it (references.py),
    and a literal secret in an Http action (secrets.py).

    `schema` is an optional snapshot of your Dataverse tables: with it, tables, columns and choice values used by
    Dataverse actions are checked too (schemas.py). Without it, those checks do not run.
    """
    problems: list[str] = []
    top = _map(definition.get("actions"))
    all_actions: set[str] = set(_map(definition.get("triggers")))
    variables: set[str] = set()
    for _, actions in _scopes(top):
        all_actions.update(actions)
        for action in actions.values():
            body = _map(action)
            if body.get("type") == "InitializeVariable":
                variables.update(str(_map(v).get("name")) for v in _seq(_map(body.get("inputs")).get("variables")))

    for path, actions in _scopes(top):
        if actions and not any(not _map(a).get("runAfter") for a in actions.values()):
            problems.append(f"{path}: no action starts the scope (every action has runAfter)")
        for name, action in actions.items():
            for target in _map(_map(action).get("runAfter")):
                if target not in actions:
                    problems.append(f"{path}{name}: runAfter '{target}' is not in the same scope")

    for path, actions in _scopes(top):
        for name, action in actions.items():
            body = _map(action)
            if body.get("type") == "Terminate" and "variables(" in json.dumps(body.get("inputs")):
                problems.append(
                    f"{path}{name}: a Terminate cannot evaluate variables(); put it in a Compose first "
                    f"(terminate_with_list does)"
                )

    loops = {
        name: _map(action).get("actions")
        for _, actions in _scopes(top)
        for name, action in actions.items()
        if _map(action).get("type") == "Foreach"
    }
    for path, actions in _scopes(top):
        problems.extend(scope_rules(path, actions, loops))
        problems.extend(secret_problems(path, actions))
        if schema is not None:
            problems.extend(schema_problems(path, actions, schema))
    problems.extend(duplicate_variables(top))
    problems.extend(undeclared_parameters(definition))
    problems.extend(recurrence_problems(definition))
    problems.extend(reference_problems(definition))
    for expression in expressions(dict(definition)):
        problems.extend(expression_problems(expression))

    text = json.dumps(definition)
    if "null()" in text:
        problems.append("null(): there is no null() function in expressions; write the literal null")
    for m in re.finditer(r"\b(outputs|body|items|actions|result)\('([^']+)'\)", text):
        if m.group(2) not in all_actions:
            problems.append(f"{m.group(1)}('{m.group(2)}'): no action or trigger has that name")
    for m in re.finditer(r"variables\('([^']+)'\)", text):
        if m.group(1) not in variables:
            problems.append(f"variables('{m.group(1)}'): not initialized")
    for m in re.finditer(
        r'"type": "(SetVariable|AppendToArrayVariable|IncrementVariable|DecrementVariable|AppendToStringVariable)", "inputs": \{"name": "([^"]+)"',
        text,
    ):
        if m.group(2) not in variables:
            problems.append(f"{m.group(1)} '{m.group(2)}': not initialized")
    return sorted(set(problems))
