"""Data actions: compose, filter, select, parse JSON and tables."""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from ..types import Action, Json, RunAfter
from .ordering import with_after


def compose(value: Json, after: RunAfter | None = None) -> Action:
    """Compose: evaluates `value` once and keeps it.

    Later actions read it with
    @outputs('<name>'). Use it to name an intermediate result (a chosen row, a joined text).
    """
    return with_after({"type": "Compose", "inputs": value}, after)


def query(source: str, where: str, after: RunAfter | None = None) -> Action:
    """Filter array: items of `source` where `where` (uses item())."""
    return with_after({"type": "Query", "inputs": {"from": source, "where": where}}, after)


def select(source: str, value: Json, after: RunAfter | None = None) -> Action:
    """Select: map each item() of `source` to `value`."""
    return with_after({"type": "Select", "inputs": {"from": source, "select": value}}, after)


def parse_json(content: str, schema: Mapping[str, Json], after: RunAfter | None = None) -> Action:
    """Parse JSON: turns the text `content` into values later actions can read by name.

    `schema` is a JSON schema, for example {"type": "object", "properties": {"id": {"type": "string"}}}.
    """
    return with_after({"type": "ParseJson", "inputs": {"content": content, "schema": schema}}, after)


def table(source: str, columns: Mapping[str, str], format_: str = "HTML", after: RunAfter | None = None) -> Action:
    """Create HTML table / Create CSV table from the array `source`.

    `columns` maps each header to the expression that gives its cell, written with item():
    {"Topic": "@item()?['pidev_topic']"}. `format_` is "HTML" or "CSV".
    """
    cells: Sequence[Json] = [{"header": header, "value": value} for header, value in columns.items()]
    return with_after({"type": "Table", "inputs": {"from": source, "format": format_, "columns": cells}}, after)
