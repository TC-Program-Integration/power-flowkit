"""read_flow(): the definition (and connection references) of a flow.json, a bare definition or a solution zip."""

from __future__ import annotations

import json
import re
import zipfile
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, cast

from ..build.deployed import definition_of
from ..types import Json


@dataclass
class ImportedFlow:
    """What was read: the workflow definition, existing connection reference names and a name to start from."""

    definition: Mapping[str, Json]
    name_hint: str
    connection_references: dict[str, str] = field(default_factory=dict[str, str])


def read_flow(path: Path, select: str | None = None) -> ImportedFlow:
    """
    Reads `path`: a flow.json, a bare definition, or a solution zip (its Workflows/*.json).

    A zip with several workflows needs `select`, a part of the workflow's file name. Raises ValueError when the
    file holds no flow or the choice is not unique, and OSError or json errors when it cannot be read.
    """
    if not zipfile.is_zipfile(path):
        hint = path.parent.name if path.name == "flow.json" else path.stem
        return _from_document(json.loads(path.read_text(encoding="utf-8-sig")), hint)
    with zipfile.ZipFile(path) as archive:
        files = sorted(n for n in archive.namelist() if n.startswith("Workflows/") and n.endswith(".json"))
        if select is not None:
            files = [f for f in files if select.lower() in f.lower()]
        if len(files) != 1:
            raise ValueError(f"Expected one workflow in {path}, found {len(files)}: {', '.join(files) or 'none'}.")
        hint = re.sub(r"-[0-9A-Fa-f-]{36}$", "", Path(files[0]).stem)
        return _from_document(json.loads(archive.read(files[0]).decode("utf-8-sig")), hint)


def _from_document(document: Mapping[str, Json], hint: str) -> ImportedFlow:
    """The ImportedFlow of a parsed flow.json or bare definition."""
    data: Any = document
    references: dict[str, str] = {}
    properties: Any = data.get("properties")
    raw: Any = cast("dict[str, Any]", properties).get("connectionReferences") if isinstance(properties, dict) else None
    entries: list[Any] = list(cast("dict[str, Any]", raw).values()) if isinstance(raw, dict) else []
    for entry in entries:
        try:
            name: Any = entry["api"]["name"]
            logical: Any = entry["connection"]["connectionReferenceLogicalName"]
        except (KeyError, TypeError):
            continue
        if isinstance(name, str) and isinstance(logical, str):
            references[name] = logical
    return ImportedFlow(definition_of(document), hint, references)
