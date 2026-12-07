"""Control actions: loops, conditions, switch, scopes, try/catch, parallel branches and waiting."""

from __future__ import annotations

from collections.abc import Mapping

from ..types import Action, Actions, Json, RunAfter
from .ordering import chain, when, with_after


def foreach(items: str, actions: Actions, after: RunAfter | None = None, concurrency: int | None = None) -> Action:
    """Loop over `items` (an expression). concurrency=1 runs items one at a time (needed when they share a variable)."""
    action: Action = {"type": "Foreach", "foreach": items, "actions": actions}
    if concurrency:
        action["runtimeConfiguration"] = {"concurrency": {"repetitions": concurrency}}
    return with_after(action, after)


def condition(
    expression: Mapping[str, Json], then: Actions, otherwise: Actions | None = None, after: RunAfter | None = None
) -> Action:
    """An If. `expression` e.g. {"and": [{"greater": ["@length(...)", 0]}]}."""
    return with_after(
        {"type": "If", "expression": expression, "actions": then, "else": {"actions": otherwise or {}}}, after
    )


def switch(
    expression: str, cases: Mapping[str | int, Actions], default: Actions | None = None, after: RunAfter | None = None
) -> Action:
    """Switch on `expression`: run the actions of the case whose value equals it, else `default`.

    `cases` maps each value to compare to its actions; the cases are named Case_1, Case_2... Values are
    compared with their type: a Choice column holds a number, so write the key as an integer (2), not "2".
    """
    action: Action = {
        "type": "Switch",
        "expression": expression,
        "cases": {
            f"Case_{n}": {"case": value, "actions": chain(acts)} for n, (value, acts) in enumerate(cases.items(), 1)
        },
        "default": {"actions": chain(default or {})},
    }
    if after is not None:
        action["runAfter"] = after
    return action


def do_until(
    expression: str, actions: Actions, count: int = 60, timeout: str = "PT1H", after: RunAfter | None = None
) -> Action:
    """Repeat `actions` until `expression` is true. Stops after `count` rounds or `timeout` (ISO 8601, PT1H = 1 hour).

    Always keep both limits low: a loop that never succeeds runs until a limit stops it.
    """
    action: Action = {
        "type": "Until",
        "expression": expression,
        "limit": {"count": count, "timeout": timeout},
        "actions": chain(actions),
    }
    if after is not None:
        action["runAfter"] = after
    return action


def scope(actions: Actions, after: RunAfter | None = None) -> Action:
    """Scope: a group of actions that succeeds or fails as one, so one handler can react to all of them."""
    action: Action = {"type": "Scope", "actions": chain(actions)}
    if after is not None:
        action["runAfter"] = after
    return action


def try_catch(name: str, attempt: Actions, handle: Actions, finally_: Actions | None = None) -> Actions:
    """The try / catch / finally pattern, as three scopes: `Try_<name>`, `Catch_<name>`, `Finally_<name>`.

    `attempt` runs first. `handle` runs only when something in it failed or timed out; it can read the
    failure with @result('Try_<name>'). `finally_` (optional) runs afterwards whatever happened. The run is
    marked Failed by a Terminate you add in `handle`, otherwise the catch counts as handled and the run succeeds.
    """
    try_name, catch_name = f"Try_{name}", f"Catch_{name}"
    blocks: Actions = {
        try_name: scope(attempt),
        catch_name: scope(handle, when(try_name, "Failed", "TimedOut")),
    }
    if finally_:
        blocks[f"Finally_{name}"] = scope(finally_, {**when(try_name), **when(catch_name)})
    return blocks


def parallel(after: RunAfter, branches: Actions) -> Actions:
    """Branches that start together once `after` is satisfied, instead of one after the other.

    Spread the result into the actions of a chain(); the actions after it should name the branches in their own
    runAfter (ok("A", "B")) to wait for all of them.
    """
    return {name: with_after(branch, dict(after)) for name, branch in branches.items()}


def delay(count: int, unit: str = "Minute", after: RunAfter | None = None) -> Action:
    """Wait for `count` units (Second, Minute, Hour, Day, Week, Month)."""
    action: Action = {"type": "Wait", "inputs": {"interval": {"count": count, "unit": unit}}}
    if after is not None:
        action["runAfter"] = after
    return action


def delay_until(timestamp: str, after: RunAfter | None = None) -> Action:
    """Wait until `timestamp` (an expression or an ISO 8601 text such as 2026-01-31T09:00:00Z)."""
    action: Action = {"type": "Wait", "inputs": {"until": {"timestamp": timestamp}}}
    if after is not None:
        action["runAfter"] = after
    return action
