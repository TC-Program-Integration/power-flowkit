"""Ordering: runAfter helpers and chain()."""

from __future__ import annotations

from ..types import Action, Actions, RunAfter


def with_after(action: Action, after: RunAfter | None) -> Action:
    """Sets runAfter on `action` when `after` is given; the action is returned for chaining calls."""
    if after is not None:
        action["runAfter"] = after
    return action


#: Every status a finished action can have; "run after all of these" means "run whatever happened".
ANY_STATUS = ["Succeeded", "Failed", "Skipped", "TimedOut"]


def ok(*names: str) -> RunAfter:
    """runAfter: after these actions succeeded."""
    return {name: ["Succeeded"] for name in names}


def failed(name: str) -> RunAfter:
    """runAfter: only when this action failed."""
    return {name: ["Failed"]}


def when(name: str, *statuses: str) -> RunAfter:
    """runAfter: after `name` ended with one of `statuses` (Succeeded, Failed, Skipped, TimedOut).

    With no status, after it ended any way at all: the "run after: has failed, is skipped, has timed out,
    is successful" of the designer.
    """
    return {name: list(statuses) or list(ANY_STATUS)}


def chain(actions: Actions) -> Actions:
    """Make actions run one after the other in the order written.

    An action that already
    has runAfter (a catch() handler, a parallel branch) keeps it and does not move the chain.
    """
    previous: str | None = None
    for name, action in actions.items():
        if "runAfter" in action:
            continue
        action["runAfter"] = ok(previous) if previous else {}
        previous = name
    return actions
