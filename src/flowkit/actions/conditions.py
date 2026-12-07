"""Condition builders and the OData quote helper."""

from __future__ import annotations

from ..types import Json


def odata_quote(expression: str) -> str:
    """A value inside an OData filter's single quotes: '@{replace(<expr>, '''', '''''')}'."""
    return f"'@{{replace({expression}, '''', '''''')}}'"


def and_(*terms: Json) -> dict[str, Json]:
    """All `terms` are true."""
    return {"and": list(terms)}


def or_(*terms: Json) -> dict[str, Json]:
    """At least one of `terms` is true."""
    return {"or": list(terms)}


def not_(term: Json) -> dict[str, Json]:
    """`term` is false."""
    return {"not": term}


def equals(left: Json, right: Json) -> dict[str, Json]:
    """Left = right."""
    return {"equals": [left, right]}


def greater(left: Json, right: Json) -> dict[str, Json]:
    """Left > right."""
    return {"greater": [left, right]}


def greater_or_equals(left: Json, right: Json) -> dict[str, Json]:
    """Left >= right."""
    return {"greaterOrEquals": [left, right]}


def less(left: Json, right: Json) -> dict[str, Json]:
    """Left < right."""
    return {"less": [left, right]}


def less_or_equals(left: Json, right: Json) -> dict[str, Json]:
    """Left <= right."""
    return {"lessOrEquals": [left, right]}


def contains(collection: Json, value: Json) -> dict[str, Json]:
    """`collection` (text, array or object) contains `value`."""
    return {"contains": [collection, value]}


def is_null(value: str) -> dict[str, Json]:
    """The expression `value` is null (it has no value). Use it for a number or a choice, which `empty()` refuses.

    `empty()` takes text, an array or an object, and fails the run on an integer: a choice column holds an integer
    when it is set. `equals(value, null)` is true only when there is nothing, and false for any number.
    """
    return {"equals": [f"@{value.removeprefix('@')}", None]}


def is_empty(value: str) -> dict[str, Json]:
    """The expression `value` (e.g. "@outputs('List')?['body/value']") is empty or null."""
    return {"equals": [f"@empty({value.removeprefix('@')})", True]}
