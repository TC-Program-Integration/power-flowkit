"""The generic connector action and the connector names used in connection references."""

from __future__ import annotations

from collections.abc import Mapping

from ..types import Action, Json, RunAfter

EVERY_MINUTE = {"frequency": "Minute", "interval": 1}


#: Connector id → short name used in connection reference names ("<prefix>_<key><Short>").
CONNECTORS = {
    "shared_commondataserviceforapps": "Dataverse",
    "shared_sharepointonline": "SharePoint",
    "shared_office365": "Outlook",
    "shared_teams": "Teams",
    "shared_office365users": "Office365Users",
    "shared_approvals": "Approvals",
}


def connector(
    connection: str, operation: str, parameters: Mapping[str, Json], after: RunAfter | None = None, **extra: Json
) -> Action:
    """Any connector action (OpenApiConnection). `connection` is the connector id, e.g. "shared_teams"."""
    action: Action = {
        "type": "OpenApiConnection",
        "inputs": {
            "host": {
                "connectionName": connection,
                "operationId": operation,
                "apiId": f"/providers/Microsoft.PowerApps/apis/{connection}",
            },
            "parameters": parameters,
            "authentication": "@parameters('$authentication')",
        },
    }
    if after is not None:
        action["runAfter"] = after
    action.update(extra)
    return action
