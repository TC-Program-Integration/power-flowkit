"""Python source nodes (calls and scopes) and their formatting as readable, mostly Black-shaped text."""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass, field

_WIDTH = 100


@dataclass
class Call:
    """A call of a flowkit helper: its name, positional arguments and keyword arguments."""

    func: str
    args: list[object] = field(default_factory=list[object])
    kwargs: dict[str, object] = field(default_factory=dict[str, object])


@dataclass
class Entries:
    """A dict literal of named actions: (name, node, comment) rows, wrapped in chain() when `chained`."""

    items: list[tuple[str, object, str | None]] = field(default_factory=list[tuple[str, object, str | None]])
    chained: bool = False


def fmt(node: object, level: int = 0) -> str:
    """The source text of `node` indented for nesting `level`: on one line when it is short, else one item per line."""
    flat = _flat(node)
    if flat is not None and len(flat) + 4 * level <= _WIDTH:
        return flat
    pad, inner = "    " * level, "    " * (level + 1)
    if isinstance(node, Call):
        rows = [f"{inner}{fmt(a, level + 1)}," for a in node.args]
        rows += [f"{inner}{k}={fmt(v, level + 1)}," for k, v in node.kwargs.items()]
        return f"{node.func}(\n" + "\n".join(rows) + f"\n{pad})"
    if isinstance(node, Entries):
        rows: list[str] = []
        for name, child, comment in node.items:
            if comment:
                rows.append(f"{inner}# {comment}")
            rows.append(f"{inner}{_scalar(name)}: {fmt(child, level + 1)},")
        body = "{\n" + "\n".join(rows) + f"\n{pad}}}"
        return f"chain({body})" if node.chained else body
    if isinstance(node, Mapping):
        pairs = [f"{inner}{fmt(k, level + 1)}: {fmt(v, level + 1)}," for k, v in node.items()]  # type: ignore[reportUnknownVariableType]
        return "{\n" + "\n".join(pairs) + f"\n{pad}}}"
    if not isinstance(node, (list, tuple)):
        return _scalar(node)
    items = [f"{inner}{fmt(v, level + 1)}," for v in node]  # type: ignore[reportGeneralTypeIssues,reportUnknownVariableType]
    return "[\n" + "\n".join(items) + f"\n{pad}]"


def _scalar(value: object) -> str:
    """A Python literal for a JSON scalar."""
    if value is None or isinstance(value, bool):
        return repr(value)
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False)
    return repr(value)


def _flat(node: object) -> str | None:
    """The one-line text of `node`, or None when it holds a non-empty scope or comment (which need lines)."""
    if isinstance(node, Call):
        parts = [_flat(a) for a in node.args] + [
            None if (v := _flat(x)) is None else f"{k}={v}" for k, x in node.kwargs.items()
        ]
        return None if None in parts else f"{node.func}({', '.join(p for p in parts if p is not None)})"
    if isinstance(node, Entries):
        return None if node.items else "{}"
    if isinstance(node, Mapping):
        pairs = [(_flat(k), _flat(v)) for k, v in node.items()]  # type: ignore[reportUnknownVariableType]
        if any(k is None or v is None for k, v in pairs):
            return None
        return "{" + ", ".join(f"{k}: {v}" for k, v in pairs) + "}"
    if isinstance(node, (list, tuple)):
        parts = [_flat(v) for v in node]  # type: ignore[reportUnknownVariableType]
        return None if None in parts else "[" + ", ".join(p for p in parts if p is not None) + "]"
    return _scalar(node)
