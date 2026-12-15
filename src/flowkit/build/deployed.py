"""Reading a deployed flow: the definition inside a flow.json, a bare definition or an exported solution zip."""

from __future__ import annotations

import json
import re
import zipfile
from collections.abc import Mapping
from pathlib import Path

from ..types import Json


def definition_of(document: Mapping[str, Json]) -> Mapping[str, Json]:
    """The workflow definition of a flow.json (`properties.definition`) or a bare definition. Raises ValueError."""
    properties = document.get("properties")
    nested = properties.get("definition") if isinstance(properties, Mapping) else None
    if isinstance(nested, Mapping):
        return nested
    if "triggers" in document or "actions" in document:
        return document
    raise ValueError("No flow definition found (expected properties.definition, or triggers and actions).")


def read_deployed(path: Path, name: str, workflow_id: str) -> Mapping[str, Json]:
    """
    The definition in `path`: a .json file, or a solution zip (its Workflows/*.json).

    In a zip with several workflows the one is picked by `workflow_id` (the GUID in its file name), then by `name`.
    Raises ValueError when none or several match, OSError/json errors when the file cannot be read.
    """
    if not zipfile.is_zipfile(path):
        return definition_of(json.loads(path.read_text(encoding="utf-8")))
    with zipfile.ZipFile(path) as archive:
        files = [n for n in archive.namelist() if n.startswith("Workflows/") and n.endswith(".json")]
        if not files:
            raise ValueError(f"{path} has no Workflows/*.json.")
        chosen = _choose(files, name, workflow_id)
        return definition_of(json.loads(archive.read(chosen).decode("utf-8-sig")))


def _choose(files: list[str], name: str, workflow_id: str) -> str:
    """The one workflow file for the flow: the only file, else the GUID match, else the name match."""
    if len(files) == 1:
        return files[0]
    plain = re.sub(r"[^A-Za-z0-9]", "", name).lower()
    for matches in (
        [f for f in files if workflow_id.lower() in f.lower()],
        [f for f in files if Path(f).name.lower().startswith(plain + "-")],
    ):
        if len(matches) == 1:
            return matches[0]
    raise ValueError(f"Cannot tell which of {', '.join(files)} is the flow {name}.")
