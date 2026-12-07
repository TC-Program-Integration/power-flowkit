"""Output: one build of a project's solutions, checks first, then each flow's JSON once, flows.json and one zip per solution."""

from __future__ import annotations

import json
from pathlib import Path
from typing import TYPE_CHECKING

from ..check import FlowCheckError, check
from ..types import Json

if TYPE_CHECKING:
    from .flow import Flow
    from .solution import Solution


def write_project(solutions: list[Solution], out_dir: Path, only: str | None = None) -> list[tuple[Solution, Path]]:
    """
    Checks every flow once, writes each flow's out/<key>/flow.json once and out/flows.json, then one zip per solution.

    `solutions` is the whole project (the home first). `only` names one solution to write: then only its flows
    are written, but out/flows.json still lists every solution a flow is in. Returns each written solution with its zip.
    Raises ValueError for an unusable solution or an unknown `only`, FlowCheckError when a flow does not check.
    """
    written = [s for s in solutions if only is None or s.unique_name == only]
    if not written:
        raise ValueError(f'No solution named "{only}" to build.')
    for solution in written:
        solution.validate()
    flows = _unique_flows(written)
    problems = [f"{f.name}: {p}" for f in flows for p in check(f.definition())]
    if problems:
        raise FlowCheckError("\n".join(problems))
    prefix = written[0].flow_prefix
    out_dir.mkdir(parents=True, exist_ok=True)
    for flow in flows:
        (out_dir / flow.key).mkdir(exist_ok=True)
        (out_dir / flow.key / "flow.json").write_text(json.dumps(flow.to_json(prefix), indent=2), encoding="utf-8")
    listing = [_listing_entry(f, solutions, written[0]) for f in flows]
    (out_dir / "flows.json").write_text(json.dumps(listing, indent=2), encoding="utf-8")
    return [(solution, solution.write_zip(out_dir)) for solution in written]


def _unique_flows(solutions: list[Solution]) -> list[Flow]:
    """The distinct flows of `solutions`, in order. Raises ValueError when two different flows share a key."""
    found: dict[str, Flow] = {}
    for solution in solutions:
        for flow in solution.flows:
            known = found.setdefault(flow.key, flow)
            if known is not flow:
                raise ValueError(f"Two different flows share the key {flow.key}.")
    return list(found.values())


def _listing_entry(flow: Flow, solutions: list[Solution], any_solution: Solution) -> dict[str, Json]:
    """One out/flows.json entry: key, name (and nameFr if set), workflow id and the solutions holding the flow."""
    members = [s.unique_name for s in solutions if any(f is flow for f in s.flows)]
    entry: dict[str, Json] = {
        "key": flow.key,
        "name": flow.name,
        "workflowId": flow.id(any_solution),
        "solutions": members,
    }
    if flow.name_fr is not None:
        entry["nameFr"] = flow.name_fr
    return entry
