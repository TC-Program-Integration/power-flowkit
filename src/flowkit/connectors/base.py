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
    "shared_excelonlinebusiness": "Excel",
    "shared_planner": "Planner",
}


def connector(
    connection: str,
    operation: str,
    parameters: Mapping[str, Json],
    after: RunAfter | None = None,
    *,
    api_id: str | None = None,
    authentication: Json = "@parameters('$authentication')",
    **extra: Json,
) -> Action:
    """Any connector action (OpenApiConnection). `connection` is the connector id, e.g. "shared_teams".

    `api_id` overrides the connector's apiId (a second connection to one connector is named like
    "shared_office365_1" but keeps the same apiId); `authentication=None` leaves the key out.
    `extra` keys go on the action itself, for example runtimeConfiguration.
    """
    inputs: dict[str, Json] = {
        "host": {
            "connectionName": connection,
            "operationId": operation,
            "apiId": api_id or f"/providers/Microsoft.PowerApps/apis/{connection}",
        },
        "parameters": parameters,
    }
    if authentication is not None:
        inputs["authentication"] = authentication
    action: Action = {"type": "OpenApiConnection", "inputs": inputs}
    if after is not None:
        action["runAfter"] = after
    action.update(extra)
    return action
