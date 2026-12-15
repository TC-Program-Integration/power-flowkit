"""Planner: create a task."""

from __future__ import annotations

from ..types import Action, RunAfter
from .base import connector


def create_planner_task(group_id: str, plan_id: str, title: str, after: RunAfter | None = None) -> Action:
    """Planner: create a task in a plan (CreateTask_V3). `group_id` is the Microsoft 365 group that owns the plan."""
    parameters = {"body/groupId": group_id, "body/planId": plan_id, "body/title": title}
    return connector("shared_planner", "CreateTask_V3", parameters, after)
