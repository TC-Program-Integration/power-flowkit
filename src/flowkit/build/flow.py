"""Flow: one cloud flow and the JSON Power Automate stores for it."""

from __future__ import annotations

import json
import re
import uuid
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from ..connectors import CONNECTORS
from ..types import Actions, Json
from .environment import EnvironmentVariable

if TYPE_CHECKING:
    from .solution import Solution


@dataclass
class Flow:
    """One cloud flow: its name, trigger and actions, plus how it is identified in a solution."""

    name: str
    """Display name in Power Automate."""
    key: str
    """PascalCase id used in connection reference names: <prefix>_<key><Connector>."""
    trigger: Actions
    actions: Actions
    name_fr: str | None = None
    """French display name (LCID 1036) in Dataverse solutions."""
    description: str = ""
    workflow_id: str | None = None
    """Fixed GUID so a re-import updates the same flow. Default: derived from the home solution's name and `key`.
    A flow in more than one solution must set it (see solutions_for())."""
    connection_label: str | None = None
    """Connection reference display names: "<label> - <Connector>". Default: the flow name."""
    environment_variables: list[EnvironmentVariable] = field(default_factory=list[EnvironmentVariable])
    """Environment variables the actions read (`variable.expression`); each becomes a parameter of the flow."""

    connection_references: dict[str, str] = field(default_factory=dict[str, str])
    """Existing connection reference names, preserved when updating a deployed flow."""

    def id(self, solution: Solution) -> str:
        """The workflow GUID: `workflow_id` if set, else one derived from the home solution's name and `key`.

        The home name is the same for every solution of a project, so the id does not depend on which zip is built.
        """
        home = solution.home_name
        return self.workflow_id or str(uuid.uuid5(uuid.NAMESPACE_URL, f"pp-starter/{home}/{self.key}"))

    def connectors(self) -> list[str]:
        """Connector ids the flow uses (e.g. shared_sharepointonline), found in its actions and trigger."""
        found = re.findall(r'"connectionName": "([^"]+)"', json.dumps([self.trigger, self.actions]))
        return sorted(set(found))

    def connection_reference(self, prefix: str, connection: str) -> str:
        """Logical name of the connection reference for `connection`: <prefix>_<key><Connector>."""
        return (
            self.connection_references.get(connection)
            or f"{prefix}_{self.key}{CONNECTORS.get(connection, connection.removeprefix('shared_'))}"
        )

    def definition(self) -> dict[str, Json]:
        """The Logic Apps workflow definition: schema, parameters, trigger and actions. check() reads this."""
        parameters: dict[str, Json] = {
            "$connections": {"defaultValue": {}, "type": "Object"},
            "$authentication": {"defaultValue": {}, "type": "SecureObject"},
        }
        for variable in self.environment_variables:
            parameters[variable.parameter_name] = variable.parameter()
        return {
            "$schema": "https://schema.management.azure.com/providers/Microsoft.Logic/schemas/2016-06-01/workflowdefinition.json#",
            "contentVersion": "1.0.0.0",
            "parameters": parameters,
            "triggers": self.trigger,
            "actions": self.actions,
        }

    def to_json(self, prefix: str) -> dict[str, Json]:
        """The flow file as Power Automate stores it in a solution (Workflows/<name>.json)."""
        return {
            "properties": {
                "connectionReferences": {
                    c: {
                        "runtimeSource": "embedded",
                        "connection": {"connectionReferenceLogicalName": self.connection_reference(prefix, c)},
                        "api": {"name": c},
                    }
                    for c in self.connectors()
                },
                "definition": self.definition(),
            },
            "schemaVersion": "1.0.0.0",
        }
