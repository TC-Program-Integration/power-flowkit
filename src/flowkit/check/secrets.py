"""Secret detection: literal credentials in the HTTP actions of a flow, which would be stored in the flow and its run history."""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence

from ..types import Json

_SECRET_NAME = r"(?:password|passwd|pwd|secret|client_secret|api[_-]?key|access[_-]?token|token|sig)"
_IN_URI = re.compile(rf"(?i)[?&;]({_SECRET_NAME})=([^&@{{#]+)")
_SCHEME = re.compile(r"(?i)^(bearer|basic)\s+(\S{8,})$")
_NAMED_HEADERS = ("authorization", "x-api-key", "api-key", "apikey", "ocp-apim-subscription-key", "x-functions-key")
_OPAQUE = re.compile(r"^[A-Za-z0-9+/=_\-]{32,}$")


def _map(value: Json) -> Mapping[str, Json]:
    """`value` if it is a JSON object, else an empty one."""
    if isinstance(value, Sequence) or not isinstance(value, Mapping):
        return {}
    return value


def _is_expression(value: str) -> bool:
    """True when `value` is computed (`@parameters(...)`, `Bearer @{...}`), so it holds no literal secret."""
    return value.startswith("@") or "@{" in value


def _literal_secret(name: str, value: str) -> str | None:
    """Why the header or query `name` with literal `value` looks like a secret, or None."""
    if not value or _is_expression(value):
        return None
    lowered = name.lower()
    if _SCHEME.match(value):
        return f"{name} holds a literal {value.split()[0]} credential"
    if lowered in _NAMED_HEADERS:
        return f"{name} holds a literal credential"
    if re.fullmatch(rf"(?i){_SECRET_NAME}", name):
        return f"{name} holds a literal credential"
    if _OPAQUE.match(value) and re.search(r"\d", value) and re.search(r"[A-Za-z]", value):
        return f"{name} holds a long opaque literal (a key or token?)"
    return None


def secret_problems(path: str, actions: Mapping[str, Json]) -> list[str]:
    """Problems for the HTTP actions of one scope: literal secrets in `headers`, `queries` and `uri`."""
    found: list[str] = []
    for name, action in actions.items():
        if not isinstance(action, Mapping) or action.get("type") != "Http":
            continue
        inputs = action.get("inputs")
        if not isinstance(inputs, Mapping):
            continue
        where = f"{path}{name}"
        for section in ("headers", "queries"):
            for key, value in _map(inputs.get(section)).items():
                reason = _literal_secret(key, value) if isinstance(value, str) else None
                if reason:
                    found.append(f"{where}: {reason} in {section}; use an environment variable or a connection instead")
        uri = inputs.get("uri")
        match = _IN_URI.search(uri) if isinstance(uri, str) and not _is_expression(uri) else None
        if match:
            found.append(f"{where}: uri holds a literal {match.group(1)}= value; use an environment variable instead")
    return found
