"""Teams: post a message in a channel."""

from __future__ import annotations

from ..types import Action, RunAfter
from .base import connector


def post_teams_message(team_id: str, channel_id: str, message: str, after: RunAfter | None = None) -> Action:
    """Teams: post `message` (HTML) in a channel as Flow bot."""
    return connector(
        "shared_teams",
        "PostMessageToConversation",
        {
            "poster": "Flow bot",
            "location": "Channel",
            "body/recipient/groupId": team_id,
            "body/recipient/channelId": channel_id,
            "body/messageBody": message,
        },
        after,
    )
