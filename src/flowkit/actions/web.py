"""Web actions: HTTP calls and the responses to a web request or a Power App."""

from __future__ import annotations

from collections.abc import Mapping

from ..types import Action, Json, RunAfter
from .ordering import with_after


def http(
    method: str,
    uri: str,
    headers: Mapping[str, str] | None = None,
    body: Json = None,
    queries: Mapping[str, str] | None = None,
    after: RunAfter | None = None,
    **extra: Json,
) -> Action:
    """HTTP: call a web address. A premium action: every user of the flow needs a license that includes it.

    Never put a secret in `headers` or `uri`: it would be stored in the flow and shown in the run history.
    `extra` keys go on the action itself, for example runtimeConfiguration={"secureData": {"properties": ["inputs", "outputs"]}}.
    """
    inputs: dict[str, Json] = {"method": method, "uri": uri}
    for key, value in (("headers", headers), ("queries", queries), ("body", body)):
        if value is not None:
            inputs[key] = value
    action: Action = {"type": "Http", "inputs": inputs}
    action.update(extra)
    return with_after(action, after)


def response(
    status_code: int = 200, body: Json = None, headers: Mapping[str, str] | None = None, after: RunAfter | None = None
) -> Action:
    """Response: the answer to a flow started by http_request_trigger() (a flow that never answers times out)."""
    inputs: dict[str, Json] = {"statusCode": status_code}
    if headers is not None:
        inputs["headers"] = headers
    if body is not None:
        inputs["body"] = body
    return with_after({"type": "Response", "kind": "Http", "inputs": inputs}, after)


def respond_to_powerapp(
    outputs: Mapping[str, Json], types: Mapping[str, str] | None = None, after: RunAfter | None = None
) -> Action:
    """Respond to a Power App or flow: the values a Power Apps button or a calling flow gets back.

    `outputs` is {name: value}; `types` gives each output's type ("string" by default, "number" or "boolean").
    Arrays and objects cannot be returned this way: return them as text with string(...) and parse them in the app.
    The same outputs must be returned on every Response of the flow.
    """
    kinds = types or {}
    schema: Json = {
        "type": "object",
        "properties": {
            name: {"title": name, "x-ms-dynamically-added": True, "type": kinds.get(name, "string")} for name in outputs
        },
    }
    action: Action = {
        "type": "Response",
        "kind": "PowerApp",
        "inputs": {"statusCode": 200, "body": outputs, "schema": schema},
    }
    return with_after(action, after)
