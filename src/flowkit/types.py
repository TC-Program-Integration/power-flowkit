"""The JSON types the helpers build and take."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import TypeAlias

#: Anything that can be written as JSON. Mapping/Sequence (not dict/list) so a dict[str, str] fits.
Json: TypeAlias = "str | int | float | bool | Mapping[str, Json] | Sequence[Json] | None"
#: One action or trigger body, as built by the helpers below.
Action: TypeAlias = dict[str, Json]
#: Actions by name, in run order.
Actions: TypeAlias = dict[str, Action]
#: runAfter: action name → statuses.
RunAfter: TypeAlias = dict[str, Json]
