"""Run options any action can carry: retry, timeout, hidden data and tracked properties."""

from __future__ import annotations

from collections.abc import Mapping

from ..types import Action, Json


def runtime_config(action: Action) -> dict[str, Json]:
    """The action's runtimeConfiguration as a dict, created (and kept) on the action when missing."""
    current = action.get("runtimeConfiguration")
    runtime: dict[str, Json] = dict(current) if isinstance(current, Mapping) else {}
    action["runtimeConfiguration"] = runtime
    return runtime


def with_options(
    action: Action,
    retries: int | None = None,
    retry_interval: str = "PT20S",
    timeout: str | None = None,
    secure: bool = False,
    tracked: Mapping[str, str] | None = None,
) -> Action:
    """Adds run options to `action` and returns it.

    retries: retry a failed call that many times, `retry_interval` apart (ISO 8601, "PT20S").
    timeout: ISO 8601 limit for the action ("PT10M").
    secure: hide the action's inputs and outputs in the run history.
    tracked: {name: expression} values shown in the run history.
    """
    inputs = action.get("inputs")
    if retries is not None and isinstance(inputs, dict):
        policy: dict[str, Json] = {"type": "fixed", "count": retries, "interval": retry_interval}
        inputs["retryPolicy"] = policy if retries else {"type": "none"}
    if timeout is not None:
        action["limit"] = {"timeout": timeout}
    if secure:
        runtime_config(action)["secureData"] = {"properties": ["inputs", "outputs"]}
    if tracked:
        action["trackedProperties"] = dict(tracked)
    return action
