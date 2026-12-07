"""Dataverse: the generic action, the row-change trigger and row helpers."""

from __future__ import annotations

from collections.abc import Mapping

from ..types import Action, Actions, Json, RunAfter
from .base import connector


def dataverse(operation: str, parameters: Mapping[str, Json], after: RunAfter | None = None) -> Action:
    """A Dataverse action.

    Common operations and parameters:

      ListRecords    entityName (entity SET name, e.g. "accounts"), $select, $filter, $top, $orderby
      GetItem        entityName, recordId, $select
      CreateRecord   entityName, "item/<column>": value, "item/<Nav>@odata.bind": "/<set>(<id>)"
      UpdateRecord   entityName, recordId, "item/<column>": value
      DeleteRecord   entityName, recordId

    Lookups are written with their navigation property name, which is case-sensitive
    (often the schema name, e.g. pidev_Position); check it in the table's relationships.
    """
    return connector("shared_commondataserviceforapps", operation, parameters, after)


def dataverse_trigger(
    table: str,
    message: str = "Added",
    scope: str = "Organization",
    filter_columns: list[str] | None = None,
    filter_expression: str | None = None,
) -> Actions:
    """When a row is added, modified or deleted. message: Added, Modified, AddedOrModified, Deleted."""
    messages = {"Added": 1, "Deleted": 2, "Modified": 3, "AddedOrModified": 4}
    scopes = {"User": 1, "BusinessUnit": 2, "ParentChildBusinessUnits": 3, "Organization": 4}
    params: Action = {
        "subscriptionRequest/message": messages[message],
        "subscriptionRequest/entityname": table,
        "subscriptionRequest/scope": scopes[scope],
    }
    if filter_columns:
        params["subscriptionRequest/filteringattributes"] = ",".join(filter_columns)
    if filter_expression:
        params["subscriptionRequest/filterexpression"] = filter_expression
    trigger = connector("shared_commondataserviceforapps", "SubscribeWebhookTrigger", params)
    trigger["type"] = "OpenApiConnectionWebhook"
    return {"When_a_row_is_changed": trigger}


def list_rows(
    entity: str,
    select: str | None = None,
    filter_: str | None = None,
    top: int | None = None,
    order_by: str | None = None,
    expand: str | None = None,
    fetch_xml: str | None = None,
    after: RunAfter | None = None,
) -> Action:
    """List rows of the entity SET name `entity` (e.g. "accounts").

    select: comma-separated columns. filter_: OData filter. expand: OData $expand ("primarycontactid($select=fullname)").
    fetch_xml: a FetchXML query (use it for joins and aggregates).
    """
    options = {
        "$select": select,
        "$filter": filter_,
        "$top": top,
        "$orderby": order_by,
        "$expand": expand,
        "fetchXml": fetch_xml,
    }
    parameters: dict[str, Json] = {"entityName": entity}
    parameters.update({key: value for key, value in options.items() if value is not None})
    return dataverse("ListRecords", parameters, after)


def _columns(columns: Mapping[str, Json]) -> dict[str, Json]:
    """Prefixes each column with "item/", the way the connector names the row's values."""
    return {f"item/{name}": value for name, value in columns.items()}


def add_row(entity: str, columns: Mapping[str, Json], after: RunAfter | None = None) -> Action:
    """Add a row; `columns` is {column: value}. A lookup is "<NavigationProperty>@odata.bind": "/<set>(<id>)"."""
    return dataverse("CreateRecord", {"entityName": entity, **_columns(columns)}, after)


def update_row(entity: str, record_id: str, columns: Mapping[str, Json], after: RunAfter | None = None) -> Action:
    """Update the row `record_id`; only the given `columns` change.

    Uses UpdateOnlyRecord ("Update a row"): it fails when the row is missing. The connector's UpdateRecord is
    "Upsert a row", which would create the row instead.
    """
    return dataverse("UpdateOnlyRecord", {"entityName": entity, "recordId": record_id, **_columns(columns)}, after)


def delete_row(entity: str, record_id: str, after: RunAfter | None = None) -> Action:
    """Delete the row `record_id`."""
    return dataverse("DeleteRecord", {"entityName": entity, "recordId": record_id}, after)


def perform_action(name: str, inputs: Mapping[str, Json] | None = None, after: RunAfter | None = None) -> Action:
    """Run the unbound Dataverse action `name` (a custom API or action), with `inputs` as {parameter: value}."""
    return dataverse("PerformUnboundAction", {"actionName": name, **_columns(inputs or {})}, after)
