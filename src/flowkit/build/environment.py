"""Environment variables: values that differ per environment (a mailbox, a URL), declared by a flow.

A flow reads one with `variable.expression` (`@parameters('<Display name> (<schema name>)')`). The
solution carries the variable's definition, so importing it creates the variable. Each environment's
value is set after the import (Power Apps > Solutions > Environment variables, or a deployment
settings file); the default is only for development.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Literal

from ..types import Json
from .xml import escape_xml, render_template

EnvironmentType = Literal["String", "Number", "Boolean", "JSON"]

DATAVERSE_TYPE: dict[EnvironmentType, int] = {
    "String": 100000000,
    "Number": 100000001,
    "Boolean": 100000002,
    "JSON": 100000003,
}
"""The `type` code Dataverse stores for each kind (read from the stringmap table)."""

FLOW_TYPE: dict[EnvironmentType, str] = {"String": "String", "Number": "Int", "Boolean": "Bool", "JSON": "Object"}
"""The parameter type a flow declares for each kind. Number, Boolean and JSON are not yet seen in a dev flow."""

EMPTY_DEFAULT: dict[EnvironmentType, Json] = {"String": "", "Number": 0, "Boolean": False, "JSON": {}}
"""The flow parameter's default when the variable has no default."""


@dataclass(frozen=True)
class EnvironmentVariable:
    """A Dataverse environment variable a flow reads. Flows that declare the same settings share one; different settings are an error."""

    schema_name: str
    """Logical name. In a solution it starts with the publisher prefix and "_", e.g. contoso_SharedMailbox."""
    display_name: str
    """Name shown in Power Automate; the flow's parameter is "<display name> (<schema name>)"."""
    type: EnvironmentType = "String"
    default: str | int | bool | None = None
    """Value for development. For a JSON variable, the JSON text. None means no default."""
    description: str = ""
    display_name_fr: str | None = None
    """French display name (LCID 1036) in Dataverse solutions."""
    description_fr: str | None = None
    """French description (LCID 1036) in Dataverse solutions."""

    def __post_init__(self) -> None:
        """Raises ValueError when the schema name, display name or default does not fit the type."""
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", self.schema_name):
            raise ValueError(
                f'Environment variable name "{self.schema_name}" may only use letters, digits and _, starting with a letter.'
            )
        if not self.display_name or "'" in self.display_name:
            raise ValueError(f'Display name "{self.display_name}" must not be empty or contain a single quote.')
        if self.display_name_fr is not None and not self.display_name_fr.strip():
            raise ValueError(f'French display name of "{self.schema_name}" must not be empty.')
        if self.default is not None and not _fits(self.type, self.default):
            raise ValueError(f'Default {self.default!r} of "{self.schema_name}" is not a {self.type} value.')

    @property
    def parameter_name(self) -> str:
        """The flow parameter's name: "<display name> (<schema name>)"."""
        return f"{self.display_name} ({self.schema_name})"

    @property
    def expression(self) -> str:
        """The value as an expression: @parameters('<parameter name>'). Use it as a whole action input."""
        return f"@parameters('{self.parameter_name}')"

    @property
    def interpolated(self) -> str:
        """The value inside a text: @{parameters('<parameter name>')}. Use it within a longer string."""
        return f"@{{parameters('{self.parameter_name}')}}"

    def parameter(self) -> dict[str, Json]:
        """The flow's `parameters` entry for this variable: the type, the development default and the schema name."""
        default: Json = EMPTY_DEFAULT[self.type] if self.default is None else self.default
        if self.type == "JSON" and self.default is not None:
            default = json.loads(str(self.default))
        return {
            "defaultValue": default,
            "type": FLOW_TYPE[self.type],
            "metadata": {"schemaName": self.schema_name, "description": self.description},
        }


def _fits(kind: EnvironmentType, value: str | int | bool) -> bool:
    """True when `value` is the right Python type for `kind`, and a valid JSON text for JSON."""
    if kind == "Boolean":
        return isinstance(value, bool)
    if kind == "Number":
        return isinstance(value, int) and not isinstance(value, bool)
    if kind == "JSON":
        return isinstance(value, str) and _is_json(value)
    return isinstance(value, str)


def _is_json(text: str) -> bool:
    """True when `text` parses as JSON."""
    try:
        json.loads(text)
    except json.JSONDecodeError:
        return False
    return True


def collect(declarations: Iterable[EnvironmentVariable]) -> dict[str, EnvironmentVariable]:
    """The distinct variables of a solution, by schema name.

    Raises ValueError when one schema name is declared with different settings.
    """
    found: dict[str, EnvironmentVariable] = {}
    for variable in declarations:
        known = found.setdefault(variable.schema_name, variable)
        if known != variable:
            raise ValueError(
                f'Environment variable "{variable.schema_name}" is declared twice with different settings: '
                f"{known} and {variable}."
            )
    return found


def _dataverse_text(variable: EnvironmentVariable) -> str:
    """The default as Dataverse stores it: text, a Boolean as yes or no (as the dev environment's rows show)."""
    if isinstance(variable.default, bool):
        return "yes" if variable.default else "no"
    return str(variable.default)


def definition_xml(variable: EnvironmentVariable, version: str) -> str:
    """environmentvariabledefinition.xml for `variable`, the file a solution import reads. `version` is the solution's version."""
    default = (
        "" if variable.default is None else f"  <defaultvalue>{escape_xml(_dataverse_text(variable))}</defaultvalue>\n"
    )
    display_fr = (
        ""
        if variable.display_name_fr is None
        else f'<label description="{escape_xml(variable.display_name_fr)}" languagecode="1036" />'
    )
    desc_fr = (
        ""
        if variable.description_fr is None
        else f'<label description="{escape_xml(variable.description_fr)}" languagecode="1036" />'
    )
    return render_template(
        "environment-variable.xml",
        schema_name=escape_xml(variable.schema_name),
        default_value=default,
        description=escape_xml(variable.description),
        description_fr=desc_fr,
        display_name=escape_xml(variable.display_name),
        display_name_fr=display_fr,
        introduced_version=escape_xml(version),
        type_code=str(DATAVERSE_TYPE[variable.type]),
    )
