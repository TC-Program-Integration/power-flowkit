"""Schema checks (opt-in): Dataverse actions against a snapshot of the tables, columns and choice values you supply.

The snapshot is a JSON object, written by you or exported from your environment's metadata::

    {"entities": {"contoso_tasks": {"columns": ["contoso_name", "contoso_status"], "choices": {"contoso_status": [1, 2]}}}}

`choices` is optional. Without a snapshot, check() does none of this.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence

from ..types import Json

_FILTER = re.compile(
    r"\b([A-Za-z_][A-Za-z0-9_]*)\s+(eq|ne|gt|ge|lt|le)\s+(-?\d+)\b|\b(?:contains|startswith|endswith)\(\s*([A-Za-z_]\w*)\s*,"
)
_FILTER_COLUMN = re.compile(r"\b([A-Za-z_][A-Za-z0-9_]*)\s+(?:eq|ne|gt|ge|lt|le)\b")
_DATAVERSE = "shared_commondataserviceforapps"


def _map(value: Json) -> Mapping[str, Json]:
    """`value` if it is a JSON object, else an empty one."""
    if isinstance(value, Sequence) or not isinstance(value, Mapping):
        return {}
    return value


def _entities(schema: Mapping[str, Json]) -> Mapping[str, Json]:
    """The "entities" object of a snapshot, or an empty one."""
    entities = schema.get("entities")
    return entities if isinstance(entities, Mapping) else {}


def _names(value: Json) -> set[str]:
    """The strings of a JSON array."""
    return (
        {v for v in value if isinstance(v, str)}
        if isinstance(value, Sequence) and not isinstance(value, str)
        else set()
    )


def schema_problems(path: str, actions: Mapping[str, Json], schema: Mapping[str, Json]) -> list[str]:
    """Problems for the Dataverse actions of one scope: unknown tables, columns and choice values."""
    entities = _entities(schema)
    found: list[str] = []
    for name, action in actions.items():
        inputs = action.get("inputs") if isinstance(action, Mapping) else None
        host = inputs.get("host") if isinstance(inputs, Mapping) else None
        parameters = inputs.get("parameters") if isinstance(inputs, Mapping) else None
        if not (
            isinstance(host, Mapping) and host.get("connectionName") == _DATAVERSE and isinstance(parameters, Mapping)
        ):
            continue
        table = parameters.get("entityName")
        if not isinstance(table, str) or table.startswith("@"):
            continue
        where = f"{path}{name}"
        definition = entities.get(table)
        if not isinstance(definition, Mapping):
            found.append(f"{where}: table '{table}' is not in the schema snapshot")
            continue
        found.extend(_column_problems(where, table, definition, parameters))
    return found


def _column_problems(
    where: str, table: str, definition: Mapping[str, Json], parameters: Mapping[str, Json]
) -> list[str]:
    """Unknown columns in $select, $filter and item/<column>, and choice values that do not exist."""
    columns = _names(definition.get("columns"))
    choices = _map(definition.get("choices"))
    used: list[tuple[str, str]] = []
    select = parameters.get("$select")
    if isinstance(select, str):
        used += [("$select", c.strip()) for c in select.split(",") if c.strip()]
    flt = parameters.get("$filter")
    if isinstance(flt, str):
        used += [("$filter", c) for c in _FILTER_COLUMN.findall(flt)]
        used += [("$filter", c) for c in re.findall(r"\b(?:contains|startswith|endswith)\(\s*([A-Za-z_]\w*)\s*,", flt)]
    used += [("item", k.removeprefix("item/")) for k in parameters if k.startswith("item/") and "@" not in k]
    found = [
        f"{where}: {section}: column '{c}' is not in table '{table}'"
        for section, c in used
        if c not in columns and not c.startswith("_")
    ]
    if isinstance(flt, str):
        for column, _, number, _ in _FILTER.findall(flt):
            allowed = _names_int(choices.get(column))
            if column and allowed and int(number) not in allowed:
                found.append(f"{where}: $filter: {number} is not a value of choice column '{column}'")
    for key, value in parameters.items():
        column = key.removeprefix("item/")
        allowed = _names_int(choices.get(column)) if key.startswith("item/") else set[int]()
        if allowed and isinstance(value, int) and not isinstance(value, bool) and value not in allowed:
            found.append(f"{where}: {key}: {value} is not a value of choice column '{column}'")
    return found


def _names_int(value: Json) -> set[int]:
    """The integers of a JSON array."""
    if isinstance(value, (str, Mapping)) or not isinstance(value, Sequence):
        return set()
    return {v for v in value if isinstance(v, int) and not isinstance(v, bool)}
