"""XML helpers: escaping and filling the solution templates in flowkit/templates."""

from __future__ import annotations

from pathlib import Path
from string import Template

_XML_ESCAPE = str.maketrans({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"})


def escape_xml(value: str) -> str:
    """XML-escapes `value` for text and attribute positions."""
    return str(value).translate(_XML_ESCAPE)


TEMPLATES = Path(__file__).resolve().parents[1] / "templates"


def render_template(template: str, /, **values: str) -> str:
    """Fills ${placeholders} in flowkit/templates/<template>; values must already be XML-escaped."""
    text = (TEMPLATES / template).read_text(encoding="utf-8")
    return Template(text).substitute(values)


def render_fragment(template: str, /, **values: str) -> str:
    """A repeated XML fragment (one workflow, one connection reference...) with its values escaped, no trailing newline."""
    return render_template(template, **{key: escape_xml(value) for key, value in values.items()}).rstrip("\n")
