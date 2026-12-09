"""Choice values: the number behind a choice label, looked up when the flow runs.

A choice column stores a number and shows a label. The numbers can differ between environments, so a flow
reads them from the stringmap table by the English label instead of writing them down. Three actions do it:

    choice_lookup(...)          List the options of the columns (stringmaps) and turn them into one object,
                                 keyed "<table>|<column>|<label>"
    require_choice_values(...)  End the run as Failed when one of the keys the flow uses was not found
    choice_value_expr(...)      The number of one key, for a whole input (or choice_value_text(...) in a text)

Docs:
https://tc-program-integration.github.io/docs/tools/libraries/power-flowkit/connectors-and-choices/#dynamic-choice-lookups
"""

from __future__ import annotations

import re
from collections.abc import Sequence

from ..actions.conditions import equals, odata_quote, or_
from ..actions.control import condition
from ..actions.data import compose, select
from ..actions.errors import terminate_failed
from ..actions.ordering import chain
from ..types import Actions
from .dataverse import list_rows

ChoiceColumn = tuple[str, str]
"""(table logical name, column logical name), e.g. ("account", "statuscode")."""

_NAME = re.compile(r"[A-Za-z][A-Za-z0-9_]*")
"""Logical names and the names of actions: letters, digits and _, starting with a letter."""


def _check_name(value: str, what: str) -> None:
    """Raises ValueError when `value` cannot be a logical name or an action name."""
    if not _NAME.fullmatch(value):
        raise ValueError(f'{what} "{value}" may only use letters, digits and _, starting with a letter.')


def _text(value: str) -> str:
    """`value` as a single-quoted expression string: the quotes inside are doubled."""
    return "'" + value.replace("'", "''") + "'"


def _key(table: str, column: str, label: str) -> str:
    """The key of one option: "<table>|<column>|<label>"."""
    return f"{table}|{column}|{label}"


def choice_lookup(columns: Sequence[ChoiceColumn], name: str = "Choice_values", language: int = 1033) -> Actions:
    """Look up the numbers of the options of `columns`, in the language `language` (1033 is English).

    Adds three actions:
      List_<name>    List rows of stringmaps for the columns (the labels and numbers)
      Select_<name>  One text per option: "<table>|<column>|<label>":<number>
      <name>         Compose: the same options as one object, read with choice_value_expr()

    None of the three has runAfter: chain() orders them one after the other, in that order, and places
    the first after the action before it. Put them in a chain().
    """
    if not columns:
        raise ValueError("choice_lookup needs at least one column.")
    _check_name(name, "Lookup name")
    terms: list[str] = []
    for table, column in columns:
        _check_name(table, "Table")
        _check_name(column, "Column")
        terms.append(
            f"(objecttypecode eq {odata_quote(_text(table))} and attributename eq {odata_quote(_text(column))})"
        )
    list_name, select_name = f"List_{name}", f"Select_{name}"
    # The labels are escaped for JSON (a backslash and a double quote), then the whole option is a text.
    pair = (
        r"""@concat('"', item()?['objecttypecode'], '|', item()?['attributename'], '|', """
        r"""replace(replace(item()?['value'], '\', '\\'), '"', '\"'), '":', string(item()?['attributevalue']))"""
    )
    return {
        list_name: list_rows(
            "stringmaps",
            select="objecttypecode,attributename,attributevalue,value",
            filter_=f"langid eq {language} and ({' or '.join(terms)})",
        ),
        select_name: select(f"@outputs('{list_name}')?['body/value']", pair),
        name: compose(f"@json(concat('{{', join(body('{select_name}'), ','), '}}'))"),
    }


def choice_value(table: str, column: str, label: str, name: str = "Choice_values") -> str:
    """The expression body (without @) of the number of option `label` of `table`.`column`, from `choice_lookup(name=...)`."""
    _check_name(name, "Lookup name")
    _check_name(table, "Table")
    _check_name(column, "Column")
    return f"outputs('{name}')?[{_text(_key(table, column, label))}]"


def choice_value_expr(table: str, column: str, label: str, name: str = "Choice_values") -> str:
    """The number of the option, as a whole value: `@outputs(...)`, for an input such as a row's column."""
    return f"@{choice_value(table, column, label, name)}"


def choice_value_text(table: str, column: str, label: str, name: str = "Choice_values") -> str:
    """The number of the option inside a text: `@{outputs(...)}`."""
    return f"@{{{choice_value(table, column, label, name)}}}"


def require_choice_values(keys: Sequence[tuple[str, str, str]], name: str = "Choice_values") -> Actions:
    """End the run as Failed (code ChoiceValueMissing) when a key of `keys` was not found by `choice_lookup`.

    `keys` is (table, column, label) for every option the flow uses. The condition is `If_<name>_missing`; its
    message lists every missing key, as "<table>|<column>|<label>". Place it right after choice_lookup().
    """
    if not keys:
        raise ValueError("require_choice_values needs at least one key.")
    _check_name(name, "Lookup name")
    missing = or_(*[equals(choice_value_expr(table, column, label, name), None) for table, column, label in keys])
    listed = ", ".join(
        f"if(equals({choice_value(table, column, label, name)}, null), {_text(_key(table, column, label) + '; ')}, '')"
        for table, column, label in keys
    )
    message = f"@{{concat({_text('Choice values not found in stringmap: ')}, {listed})}}"
    return {
        f"If_{name}_missing": condition(
            missing,
            chain({f"Terminate_{name}_missing": terminate_failed("ChoiceValueMissing", message)}),
        )
    }


__all__ = [
    "ChoiceColumn",
    "choice_lookup",
    "choice_value",
    "choice_value_expr",
    "choice_value_text",
    "require_choice_values",
]
