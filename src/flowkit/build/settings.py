"""Settings: flows/solution.json read into typed settings. Membership (which solution holds which flow) is in membership.py.

The top-level object is the home solution, as before. Its optional "flows" lists the flow folders it ships
(absent: every flow). "solutions" lists extra solutions, each with its own "flows". A flow in several solutions
is built once: every zip gets the same workflow JSON, and only the flows of its own solution.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from pathlib import Path

from ..types import Json


@dataclass
class SolutionSettings:
    """One solution as flows/solution.json describes it. `flows` is the folders it ships; None (home only) means every flow."""

    unique_name: str
    display_name: str
    version: str
    publisher: str
    prefix: str
    option_prefix: int
    display_name_fr: str | None = None
    publisher_display_name: str | None = None
    publisher_display_name_fr: str | None = None
    flows: list[str] | None = None


@dataclass
class ProjectSettings:
    """flows/solution.json: the home solution (its top-level keys) and the extra solutions under "solutions"."""

    home: SolutionSettings
    extra: list[SolutionSettings] = field(default_factory=list[SolutionSettings])


def load_settings(source: Path | Mapping[str, Json]) -> ProjectSettings:
    """
    Reads flows/solution.json, from a path or from an already parsed object, into ProjectSettings.

    Raises ValueError with a plain message for a missing or wrongly typed key, an extra solution without
    "flows", or two solutions with one unique name. Unknown flow folders are found by solutions_for().
    """
    data: Mapping[str, Json] = json.loads(source.read_text(encoding="utf-8")) if isinstance(source, Path) else source
    home = _solution(data, "flows/solution.json", None)
    raw = data.get("solutions")
    if raw is not None and not isinstance(raw, list):
        raise ValueError('flows/solution.json: "solutions" must be a list of solution objects.')
    extra: list[SolutionSettings] = []
    for index, entry in enumerate(raw or []):
        if not isinstance(entry, Mapping):
            raise ValueError(f"flows/solution.json: solutions[{index}] must be an object.")
        extra.append(_solution(entry, f"flows/solution.json: solutions[{index}]", home))
    names = [home.unique_name, *(s.unique_name for s in extra)]
    for name in names:
        if names.count(name) > 1:
            raise ValueError(f'Two solutions are named "{name}" in flows/solution.json. Each needs its own uniqueName.')
    return ProjectSettings(home=home, extra=extra)


def override_home(settings: ProjectSettings, **changes: str | int | None) -> ProjectSettings:
    """
    A copy of `settings` where the home solution takes each given value, e.g. from the command line. None keeps the file's value.

    Extra solutions are not changed: they keep what flows/solution.json gives them.
    """
    given: dict[str, str | int] = {name: value for name, value in changes.items() if value is not None}
    return replace(settings, home=replace(settings.home, **given))


def _value(data: Mapping[str, Json], key: str, where: str, fallback: str | None) -> str:
    """The text of `key`, or `fallback` when the key is missing. Raises ValueError naming `where` when there is no fallback."""
    value = data.get(key)
    if value is None:
        if fallback is None:
            raise ValueError(f'{where} has no "{key}".')
        return fallback
    return str(value)


def _solution(data: Mapping[str, Json], where: str, home: SolutionSettings | None) -> SolutionSettings:
    """One solution from its object. The home reads every key; an extra solution inherits publisher, prefix and option prefix from `home`."""
    flows_value = data.get("flows")
    if home is not None and flows_value is None:
        raise ValueError(f'{where} has no "flows": list the flow folders this solution ships, e.g. ["stale-visits"].')
    flows = None if flows_value is None else _folders(flows_value, where)
    option = _value(data, "optionPrefix", where, None if home is None else str(home.option_prefix))
    try:
        option_prefix = int(option)
    except ValueError:
        raise ValueError(f'{where}: "optionPrefix" must be a whole number, not "{option}".') from None
    display = data.get("publisherDisplayName")
    display_fr = data.get("displayNameFr")
    pub_fr = data.get("publisherDisplayNameFr")
    return SolutionSettings(
        unique_name=_value(data, "uniqueName", where, None),
        display_name=_value(data, "displayName", where, None),
        display_name_fr=None if display_fr is None else str(display_fr),
        version=_value(data, "version", where, None),
        publisher=_value(data, "publisher", where, None if home is None else home.publisher),
        prefix=_value(data, "prefix", where, None if home is None else home.prefix),
        option_prefix=option_prefix,
        publisher_display_name=((home.publisher_display_name if home else None) if display is None else str(display)),
        publisher_display_name_fr=(
            (home.publisher_display_name_fr if home else None) if pub_fr is None else str(pub_fr)
        ),
        flows=flows,
    )


def _folders(value: Json, where: str) -> list[str]:
    """The folder names in a "flows" list. Raises ValueError when it is not a list of names."""
    if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
        raise ValueError(f'{where}: "flows" must be a list of flow folder names, e.g. ["stale-visits"].')
    return [str(v) for v in value]
