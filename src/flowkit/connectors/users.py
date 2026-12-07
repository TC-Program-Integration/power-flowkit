"""Office 365 Users: a user's profile and manager."""

from __future__ import annotations

from ..types import Action, RunAfter
from .base import connector


def get_user(user: str, after: RunAfter | None = None) -> Action:
    """Office 365 Users: the profile of `user` (email or id)."""
    return connector("shared_office365users", "UserProfile_V2", {"id": user}, after)


def get_manager(user: str, after: RunAfter | None = None) -> Action:
    """Office 365 Users: the manager of `user` (email or id)."""
    return connector("shared_office365users", "Manager_V2", {"id": user}, after)
