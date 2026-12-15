"""Excel Online (Business): read the rows of a table, and add a row."""

from __future__ import annotations

from collections.abc import Mapping

from ..types import Action, Json, RunAfter
from .base import connector


def excel_rows(
    source: str,
    drive: str,
    file: str,
    table: str,
    filter_: str | None = None,
    top: int | None = None,
    after: RunAfter | None = None,
) -> Action:
    """Excel Online (Business): the rows of a table (GetItems); read them with @outputs('<name>')?['body/value'].

    `source` is "me" (OneDrive) or a SharePoint site URL; `drive` and `file` are the ids the designer shows for the
    document library and the workbook. `filter_` is an OData filter on column names, `top` caps the rows.
    """
    parameters: dict[str, Json] = {"source": source, "drive": drive, "file": file, "table": table}
    for key, value in (("$filter", filter_), ("$top", top)):
        if value is not None:
            parameters[key] = value
    return connector("shared_excelonlinebusiness", "GetItems", parameters, after)


def excel_add_row(
    source: str, drive: str, file: str, table: str, row: Mapping[str, Json], after: RunAfter | None = None
) -> Action:
    """Excel Online (Business): add a row to a table (AddRowV2); `row` is {column header: value}."""
    parameters: dict[str, Json] = {"source": source, "drive": drive, "file": file, "table": table, "item": row}
    return connector("shared_excelonlinebusiness", "AddRowV2", parameters, after)
