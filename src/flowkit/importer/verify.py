"""Verification helpers of render.py: run a proposed helper call, and turn scopes into nodes."""

from __future__ import annotations

import copy
import inspect
from collections.abc import Mapping
from typing import Any, cast

import flowkit

from .literal import Call
from .rules import Rule, Scope


def propose(rule: Rule | None, action: Mapping[str, Any]) -> list[Call]:
    """The calls `rule` proposes for `action`; a rule that meets an unexpected shape raises, which means none."""
    if rule is None:
        return []
    try:
        return rule(dict(action))
    except (KeyError, TypeError, ValueError, AttributeError, IndexError):
        return []


def parameters(func: str) -> list[str]:
    """The parameter names of the flowkit helper `func`."""
    return list(inspect.signature(getattr(flowkit, func)).parameters)


def run_call(call: Call) -> object:
    """Calls the real helper with copies of the arguments (some helpers fill in runAfter); None if it raises."""
    try:
        helper = getattr(flowkit, call.func)
        return helper(*resolve(call.args), **resolve(call.kwargs))
    except (KeyError, TypeError, ValueError, AttributeError, IndexError):
        return None


def resolve(value: Any) -> Any:
    """A deep copy of `value` where each Scope is replaced by its original actions."""
    if isinstance(value, Scope):
        return copy.deepcopy(value.actions)
    if isinstance(value, Call):
        return value
    if isinstance(value, Mapping):
        return {k: resolve(v) for k, v in cast("Mapping[str, Any]", value).items()}
    if isinstance(value, (list, tuple)):
        return [resolve(v) for v in cast("list[Any]", value)]
    return copy.deepcopy(value)
