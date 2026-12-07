"""Links file: keeps flows/flows.links.json in step with the flows a build writes, for Flows as Code.

Flows as Code reads this file to link each flow.json to its cloud flow. The build adds or updates the
entries of the flows it built; entries for other flows (linked by hand in the tool) are kept as they are.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from ..types import Json

if TYPE_CHECKING:
    from .flow import Flow
    from .solution import Solution

LINKS_FILE = "flows.links.json"
"""File name of the links file, in the project's flows folder (the folder of build-all.py)."""

BUILD_COMMAND = "pnpm flows:build"
"""buildCommand written when the file has none: Flows as Code runs it before each push."""


@dataclass(frozen=True)
class LinkedFlow:
    """One built flow as the links file lists it: workflow id, name, flow.json path (relative to flows/) and description."""

    id: str
    name: str
    file: str
    description: str


@dataclass(frozen=True)
class LinksUpdate:
    """The result of update_links(): whether the file was written, its number of entries, and a warning when it was left alone."""

    changed: bool
    flows: int
    warning: str | None = None


def linked_flows(solutions: list[Solution]) -> list[LinkedFlow]:
    """The flows of the built solutions, once each, as links to out/<key>/flow.json.

    The workflow id is the same in every solution, so the first solution gives it. Use it after a build
    succeeded; `solutions` are the solutions that were written.
    """
    if not solutions:
        return []
    found: dict[str, Flow] = {}
    for solution in solutions:
        for flow in solution.flows:
            found.setdefault(flow.key, flow)
    return [
        LinkedFlow(
            id=flow.id(solutions[0]),
            name=flow.name,
            file=f"out/{flow.key}/flow.json",
            description=flow.description,
        )
        for flow in found.values()
    ]


def update_links(path: Path, flows: list[LinkedFlow]) -> LinksUpdate:
    """Writes the built flows into the links file at `path`, leaving every other entry and key as it was.

    An entry with the same id is updated (name, file, description; an empty description is removed); a
    flow without an entry gets one. Entries are sorted by name (case-insensitive) then id. buildCommand
    is set to pnpm flows:build only when the file has none. A file that is not valid JSON, or not the
    links format, is not touched: the result carries a warning. The file is written only when its text
    changes, so its modification time stays the same otherwise.
    """
    try:
        original = path.read_bytes().decode("utf-8") if path.exists() else None
        loaded: Json = {} if original is None else json.loads(original)
    except ValueError as error:
        return LinksUpdate(False, 0, f"{path.name} is not valid JSON or UTF-8 ({error}). Not changed.")
    listed = loaded.get("flows") if isinstance(loaded, Mapping) else None
    if not isinstance(loaded, Mapping) or (listed is not None and not isinstance(listed, list)):
        return LinksUpdate(
            False, 0, f"{path.name} is not in the links format (an object with a flows list). Not changed."
        )
    entries = _merge([] if listed is None else list(listed), flows)
    entries.sort(key=_order)
    data: dict[str, Json] = dict(loaded)
    if not data.get("buildCommand"):
        data.pop("buildCommand", None)
        data = {"buildCommand": BUILD_COMMAND, **data}
    data["flows"] = entries
    text = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    if text == original:
        return LinksUpdate(False, len(entries))
    path.write_bytes(text.encode("utf-8"))
    return LinksUpdate(True, len(entries))


def _merge(entries: list[Json], flows: list[LinkedFlow]) -> list[Json]:
    """The entries with each built flow's entry updated in place (by id), then an entry for each flow that had none."""
    by_id = {flow.id: flow for flow in flows}
    present: set[str] = set()
    merged: list[Json] = []
    for entry in entries:
        flow = by_id.get(_id_of(entry) or "")
        if flow is None or not isinstance(entry, Mapping):
            merged.append(entry)
            continue
        present.add(flow.id)
        merged.append(_updated(entry, flow))
    merged.extend(_new_entry(flow) for flow in flows if flow.id not in present)
    return merged


def _id_of(entry: Json) -> str | None:
    """The id of a links entry, or None when the entry is not an object with a text id."""
    value = entry.get("id") if isinstance(entry, Mapping) else None
    return value if isinstance(value, str) else None


def _updated(entry: Mapping[str, Json], flow: LinkedFlow) -> dict[str, Json]:
    """A copy of `entry` with the built flow's name and file, and its description when it has one (removed when empty)."""
    updated: dict[str, Json] = dict(entry)
    updated["name"] = flow.name
    updated["file"] = flow.file
    if flow.description:
        updated["description"] = flow.description
    else:
        updated.pop("description", None)
    return updated


def _new_entry(flow: LinkedFlow) -> dict[str, Json]:
    """A new links entry for a built flow: id, name, file, and description when it has one."""
    entry: dict[str, Json] = {"id": flow.id, "name": flow.name, "file": flow.file}
    if flow.description:
        entry["description"] = flow.description
    return entry


def _order(entry: Json) -> tuple[str, str]:
    """The sort key of an entry: its name case-insensitively, then its id. Entries that are not objects sort first."""
    if not isinstance(entry, Mapping):
        return ("", "")
    return (str(entry.get("name", "")).casefold(), str(entry.get("id", "")))
