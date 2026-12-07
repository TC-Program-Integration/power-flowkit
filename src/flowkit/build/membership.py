"""Membership: which solution of a project holds which flow, and the warnings about a flow shared between solutions."""

from __future__ import annotations

from collections.abc import Collection, Mapping

from .flow import Flow
from .settings import ProjectSettings, SolutionSettings
from .solution import Solution


def solutions_for(
    settings: ProjectSettings, flows: Mapping[str, Flow], known: Collection[str]
) -> tuple[list[Solution], list[str]]:
    """
    The project's solutions with their flows, and the warnings to print. The home solution comes first.

    `flows` holds the loaded flows by folder name; `known` lists every flow folder that exists. Only loaded flows
    go into a solution, so building some flows leaves out the rest. A solution with no loaded flow comes back empty.
    Raises ValueError when a listed folder is unknown, or a flow in more than one solution has no fixed workflow_id.
    """
    home = settings.home
    for solution in [home, *settings.extra]:
        for folder in solution.flows or []:
            if folder not in known:
                raise ValueError(
                    f'flows/solution.json lists the unknown flow folder "{folder}" in "{solution.unique_name}" '
                    f"(there is no flows/{folder}/flow.py)."
                )
    plan = [(home, _members(home.flows, flows)), *((s, _members(s.flows, flows)) for s in settings.extra)]
    _check_shared(plan, flows)
    solutions = [
        _solution_from(s, folders, flows, None if index == 0 else home) for index, (s, folders) in enumerate(plan)
    ]
    return solutions, _prefix_warnings(solutions)


def _members(folders: list[str] | None, flows: Mapping[str, Flow]) -> list[str]:
    """The loaded folders of a solution, in order: every loaded flow when `folders` is None (the home solution)."""
    chosen = list(flows) if folders is None else folders
    return list(dict.fromkeys(f for f in chosen if f in flows))


def _check_shared(plan: list[tuple[SolutionSettings, list[str]]], flows: Mapping[str, Flow]) -> None:
    """Raises ValueError when a flow is in more than one solution but has no fixed workflow_id."""
    holders: dict[str, list[str]] = {}
    for solution, folders in plan:
        for folder in folders:
            holders.setdefault(folder, []).append(solution.unique_name)
    for folder, names in holders.items():
        flow = flows[folder]
        if len(names) > 1 and flow.workflow_id is None:
            raise ValueError(
                f'"{flow.name}" (flows/{folder}) is in the solutions {", ".join(names)}, but has no workflow_id. '
                "Without one its id is derived from the home solution's name, so renaming the home solution or "
                f"moving the flow to another home would make a new flow. Set a fixed workflow_id in flows/{folder}/flow.py."
            )


def _solution_from(
    settings: SolutionSettings, folders: list[str], flows: Mapping[str, Flow], home: SolutionSettings | None
) -> Solution:
    """The Solution for `settings` with the loaded flows of `folders`. `home` is None for the home solution itself."""
    return Solution(
        unique_name=settings.unique_name,
        display_name=settings.display_name,
        display_name_fr=settings.display_name_fr,
        publisher=settings.publisher,
        publisher_display_name=settings.publisher_display_name,
        publisher_display_name_fr=settings.publisher_display_name_fr,
        prefix=settings.prefix,
        option_prefix=settings.option_prefix,
        version=settings.version,
        flows=[flows[f] for f in folders],
        home_unique_name=None if home is None else home.unique_name,
        home_prefix=None if home is None else home.prefix,
    )


def _prefix_warnings(solutions: list[Solution]) -> list[str]:
    """A warning for each extra solution that shares a flow with the home but has another prefix."""
    home, *extra = solutions
    home_keys = {f.key for f in home.flows}
    warnings: list[str] = []
    for solution in extra:
        shared = [f.name for f in solution.flows if f.key in home_keys]
        if shared and solution.prefix != home.prefix:
            warnings.append(
                f'Solution "{solution.unique_name}" has the prefix "{solution.prefix}", but shares "{shared[0]}" with '
                f'the home solution "{home.unique_name}" ("{home.prefix}"). The flow is built once, with the prefix '
                f'"{home.prefix}": its connection references and variables keep it.'
            )
    return warnings
