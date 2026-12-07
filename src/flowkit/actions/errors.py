"""Errors: recording a failure and ending the run."""

from __future__ import annotations

from ..types import Action, Actions, RunAfter
from .data import compose
from .ordering import chain, failed, with_after
from .variables import append_to_array


def terminate_failed(code: str, message: str, after: RunAfter | None = None) -> Action:
    """Ends the run as Failed with `message` as the run's error, visible in the run history."""
    return with_after(
        {"type": "Terminate", "inputs": {"runStatus": "Failed", "runError": {"code": code, "message": message}}}, after
    )


def terminate_succeeded(after: RunAfter | None = None) -> Action:
    """Ends the run as Succeeded, skipping the actions that have not run (an early exit)."""
    action: Action = {"type": "Terminate", "inputs": {"runStatus": "Succeeded"}}
    if after is not None:
        action["runAfter"] = after
    return action


def terminate_cancelled(after: RunAfter | None = None) -> Action:
    """Ends the run as Cancelled."""
    action: Action = {"type": "Terminate", "inputs": {"runStatus": "Cancelled"}}
    if after is not None:
        action["runAfter"] = after
    return action


def terminate_with_list(variable: str, code: str, name: str = "Report_problems") -> Actions:
    """End the run as Failed, with every entry of the array variable `variable` as the error.

    The entries are joined as "a | b | c". A Terminate cannot evaluate variables() itself ("The following functions
    could not be evaluated: variables"), so the entries are joined in a Compose first; the two
    actions are `<name>_message` and `<name>`. Use it after catch() handlers collected problems.
    """
    return chain(
        {
            f"{name}_message": compose(f"@{{join(variables('{variable}'), ' | ')}}"),
            name: terminate_failed(code, f"@{{outputs('{name}_message')}}"),
        }
    )


def catch(action: str, into: str, context: str = "") -> Actions:
    """Record a failure of `action` and carry on.

    The handler `{"Record_error_<action>": ...}` runs only when `action` fails and appends its error
    message to the array variable `into`, so the loop continues and the run can end with
    terminate_failed() listing every problem. `context` is prefixed, e.g. "Item @{items('X')?['ID']}: ".
    """
    return {
        f"Record_error_{action}": append_to_array(
            into,
            f"{context}{action.replace('_', ' ')} failed: "
            f"@{{coalesce(outputs('{action}')?['body']?['error']?['message'], string(outputs('{action}')?['body']))}}",
            failed(action),
        )
    }
