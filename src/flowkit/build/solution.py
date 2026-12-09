"""Solution: an unmanaged solution that carries flows, and the zip built from it."""

from __future__ import annotations

import json
import re
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

from ..connectors import CONNECTORS
from .environment import EnvironmentVariable, collect, definition_xml
from .flow import Flow
from .output import write_project
from .xml import escape_xml, render_fragment, render_template


@dataclass
class Solution:
    """An unmanaged solution: publisher, prefix, version and the flows it carries. A flow may be in several solutions."""

    unique_name: str
    display_name: str
    publisher: str
    """Publisher UNIQUE name (no spaces). Find it in Power Apps > Solutions > Publishers or via the Dataverse Web API (`publishers` table)."""
    prefix: str
    option_prefix: int
    display_name_fr: str | None = None
    publisher_display_name: str | None = None
    publisher_display_name_fr: str | None = None
    version: str = "1.0.0.0"
    flows: list[Flow] = field(default_factory=list[Flow])
    home_unique_name: str | None = None
    """Unique name of the home solution. Set on the other solutions of a project; None means this one is the home."""
    home_prefix: str | None = None
    """Prefix the flows are built with: the home's, so a flow's connection references and variables match in every zip."""

    @property
    def home_name(self) -> str:
        """The home solution's unique name: flow ids are derived from it, so they match across solutions."""
        return self.home_unique_name or self.unique_name

    @property
    def flow_prefix(self) -> str:
        """The prefix in the flows' JSON (connection reference and variable names): the home's, or this solution's."""
        return self.home_prefix or self.prefix

    def validate(self) -> None:
        """Raises ValueError when the publisher, names, prefix, version or flow keys are unusable."""
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", self.publisher):
            raise ValueError(
                f'Publisher "{self.publisher}" looks like a display name. Use its uniquename '
                f"(find it in Power Apps > Solutions > Publishers or the Dataverse Web API `publishers` table)."
            )
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", self.unique_name):
            raise ValueError(f'Solution unique name "{self.unique_name}" may only use letters, digits and _.')
        if not re.fullmatch(r"[a-z][a-z0-9]{1,7}", self.prefix):
            raise ValueError(f'Prefix "{self.prefix}" must be 2-8 lowercase letters or digits.')
        if not re.fullmatch(r"\d+\.\d+\.\d+\.\d+", self.version):
            raise ValueError(f'Version "{self.version}" must look like 1.0.0.0.')
        keys = [f.key for f in self.flows]
        if len(keys) != len(set(keys)):
            raise ValueError(f"Two flows share a key: {keys}")
        self._variables()

    def _variables(self) -> dict[str, EnvironmentVariable]:
        """The environment variables of all flows, by schema name. Raises ValueError on a conflict or a name without the flow prefix."""
        found = collect(v for f in self.flows for v in f.environment_variables)
        for name in found:
            if not name.startswith(f"{self.flow_prefix}_"):
                raise ValueError(
                    f'Environment variable "{name}" must start with the solution prefix "{self.flow_prefix}_" '
                    f"(the publisher's prefix, as in {self.flow_prefix}_SharedMailbox)."
                )
        return found

    def zip_name(self) -> str:
        """File name of the zip: <unique name>_<version with underscores>.zip."""
        return f"{self.unique_name}_{self.version.replace('.', '_')}.zip"

    def _workflow_file(self, flow: Flow) -> str:
        """Path of the flow's JSON inside the zip: Workflows/<name without spaces>-<GUID>.json."""
        return f"Workflows/{re.sub(r'[^A-Za-z0-9]', '', flow.name)}-{flow.id(self).upper()}.json"

    def _customizations(self) -> str:
        """customizations.xml: one workflow entry per flow and one connection reference per connector used."""
        workflows: list[str] = []
        references: dict[str, tuple[str, str]] = {}
        for flow in self.flows:
            name_fr = (
                ""
                if flow.name_fr is None
                else f'\n        <LocalizedName languagecode="1036" description="{escape_xml(flow.name_fr)}" />'
            )
            workflows.append(
                render_template(
                    "workflow.xml",
                    id=escape_xml(flow.id(self)),
                    name=escape_xml(flow.name),
                    name_fr=name_fr,
                    description=escape_xml(flow.description),
                    json_file=escape_xml(self._workflow_file(flow)),
                    version=escape_xml(self.version),
                ).rstrip("\n")
            )
            for c in flow.connectors():
                label = flow.connection_label or flow.name
                references[flow.connection_reference(self.flow_prefix, c)] = (f"{label} - {CONNECTORS.get(c, c)}", c)
        refs = [
            render_fragment("connectionreference.xml", name=name, display_name=display, connector=c)
            for name, (display, c) in sorted(references.items())
        ]
        return render_template(
            "customizations.xml", workflows="\n".join(workflows), connection_references="\n".join(refs)
        )

    def _solution_xml(self) -> str:
        """solution.xml: names, version, publisher and the flows as root components."""
        roots = [render_fragment("root-component.xml", id=f.id(self)) for f in self.flows]
        roots += [
            render_template("root-component-environment-variable.xml", schema_name=escape_xml(name))
            for name in self._variables()
        ]
        display_fr = (
            ""
            if self.display_name_fr is None
            else f'\n      <LocalizedName description="{escape_xml(self.display_name_fr)}" languagecode="1036" />'
        )
        pub_fr = (
            ""
            if self.publisher_display_name_fr is None
            else f'\n        <LocalizedName description="{escape_xml(self.publisher_display_name_fr)}" languagecode="1036" />'
        )
        return render_template(
            "solution.xml",
            unique_name=escape_xml(self.unique_name),
            display_name=escape_xml(self.display_name),
            display_name_fr=display_fr,
            version=escape_xml(self.version),
            publisher=escape_xml(self.publisher),
            publisher_display_name=escape_xml(self.publisher_display_name or self.publisher),
            publisher_display_name_fr=pub_fr,
            prefix=escape_xml(self.prefix),
            option_prefix=str(self.option_prefix),
            root_components="\n".join(roots),
        )

    def write_zip(self, out_dir: Path) -> Path:
        """Writes this solution's zip into `out_dir` and returns its path. It does not check the flows: write_project() does."""
        out_dir.mkdir(parents=True, exist_ok=True)
        target = out_dir / self.zip_name()
        with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("[Content_Types].xml", render_template("content-types.xml"))
            z.writestr("solution.xml", self._solution_xml())
            z.writestr("customizations.xml", self._customizations())
            for flow in self.flows:
                z.writestr(self._workflow_file(flow), json.dumps(flow.to_json(self.flow_prefix), indent=2))
            for name, variable in self._variables().items():
                z.writestr(
                    f"environmentvariabledefinitions/{name}/environmentvariabledefinition.xml",
                    definition_xml(variable, self.version),
                )
        return target

    def build(self, out_dir: Path) -> Path:
        """Checks the flows, writes out/<key>/flow.json, out/flows.json and this solution's zip. Returns the zip path.

        For one solution on its own. A project with several solutions calls write_project() once instead.
        """
        return write_project([self], out_dir)[0][1]
