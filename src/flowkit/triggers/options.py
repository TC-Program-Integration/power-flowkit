"""Trigger options: conditions, splitOn and concurrency."""

from __future__ import annotations

from collections.abc import Sequence

from ..actions.options import runtime_config
from ..types import Actions


def trigger_options(
    trigger: Actions,
    conditions: Sequence[str] | None = None,
    split_on: str | None = None,
    concurrency: int | None = None,
) -> Actions:
    """Adds options to the one trigger in `trigger` (a trigger helper's result) and returns it.

    conditions: expressions that must all be true for a run to start ("@greater(...)").
    split_on: an array expression; one run starts per item.
    concurrency: how many runs may be active at once.
    """
    for body in trigger.values():
        if conditions:
            body["conditions"] = [{"expression": expression} for expression in conditions]
        if split_on:
            body["splitOn"] = split_on
        if concurrency:
            runtime_config(body)["concurrency"] = {"runs": concurrency}
    return trigger
