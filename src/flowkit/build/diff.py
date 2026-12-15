"""diff_definitions(): the differences between a built flow definition and a deployed (exported) one."""

from __future__ import annotations

from collections.abc import Mapping

from ..types import Json

#: Parameters whose defaultValue Power Automate fills in with the deployed connections.
_CONNECTION_PARAMETERS = ("$connections", "$authentication")


def normalize(definition: Mapping[str, Json]) -> dict[str, Json]:
    """
    A copy of `definition` without what Power Automate adds or rewrites on its own, so only real edits differ.

    Removed: the defaultValue of `$connections` and `$authentication`, and every `operationMetadataId` (the designer
    adds one to each action and trigger). A `metadata` object left empty by that is removed too.
    """
    result = _strip(definition)
    assert isinstance(result, dict)
    parameters = result.get("parameters")
    if isinstance(parameters, dict):
        for name in _CONNECTION_PARAMETERS:
            entry = parameters.get(name)
            if isinstance(entry, dict):
                entry.pop("defaultValue", None)
    return result


def _strip(value: Json) -> Json:
    """A deep copy of `value` without operationMetadataId keys (and the `metadata` objects they leave empty)."""
    if isinstance(value, Mapping):
        copy: dict[str, Json] = {}
        for key, item in value.items():
            if key == "operationMetadataId":
                continue
            stripped = _strip(item)
            if key == "metadata" and stripped == {} and item != {}:
                continue
            copy[key] = stripped
        return copy
    if isinstance(value, (list, tuple)):
        return [_strip(item) for item in value]
    return value


def diff_definitions(built: Mapping[str, Json], deployed: Mapping[str, Json]) -> list[str]:
    """
    Path-qualified differences from `built` to `deployed`; an empty list means no drift.

    Lines look like `actions.Foo.inputs.table: 'a' -> 'b'`, `actions.Bar: removed` (in the deployed flow) or
    `actions.Baz: added` (only in the deployed flow). Key order is ignored; list order is not.
    """
    found: list[str] = []
    _compare(normalize(built), normalize(deployed), "", found)
    return found


def _compare(built: Json, deployed: Json, path: str, found: list[str]) -> None:
    """Appends the differences between two JSON values found at `path` to `found`."""
    if isinstance(built, Mapping) and isinstance(deployed, Mapping):
        for key in sorted(set(built) | set(deployed)):
            where = f"{path}.{key}" if path else key
            if key not in deployed:
                found.append(f"{where}: removed")
            elif key not in built:
                found.append(f"{where}: added")
            else:
                _compare(built[key], deployed[key], where, found)
    elif isinstance(built, (list, tuple)) and isinstance(deployed, (list, tuple)):
        for index in range(max(len(built), len(deployed))):
            where = f"{path}[{index}]"
            if index >= len(deployed):
                found.append(f"{where}: removed")
            elif index >= len(built):
                found.append(f"{where}: added")
            else:
                _compare(built[index], deployed[index], where, found)
    elif built != deployed or type(built) is not type(deployed):
        found.append(f"{path or '<root>'}: {built!r} -> {deployed!r}")
