"""SharePoint: all items of a list and the item triggers."""

from __future__ import annotations

from ..types import Action, Actions, RunAfter
from .base import EVERY_MINUTE, connector


def sharepoint_items(site: str, list_id: str, after: RunAfter | None = None, minimum_items: int = 5000) -> Action:
    """All items of a SharePoint list (paged up to `minimum_items`).

    `site` is the site URL, `list_id` the list GUID (List settings > the List= value in the URL).

    Reading columns: a Person column is item?['Name']?['Email'], a Choice column
    item?['Column']?['Value'], a date-only column is a local date without time zone (use
    formatDateTime(x, 'yyyy-MM-dd'), never convertFromUtc).
    """
    return connector(
        "shared_sharepointonline",
        "GetItems",
        {"dataset": site, "table": list_id},
        after,
        runtimeConfiguration={"paginationPolicy": {"minimumItemCount": minimum_items}},
    )


def sharepoint_trigger(site: str, list_id: str, message: str = "Created") -> Actions:
    """When an item is created (message "Created") or created or modified ("Modified") in a SharePoint list."""
    operation = {"Created": "GetOnNewItems", "Modified": "GetOnUpdatedItems"}[message]
    trigger = connector(
        "shared_sharepointonline", operation, {"dataset": site, "table": list_id}, recurrence=EVERY_MINUTE
    )
    return {"When_an_item_changes": trigger}
