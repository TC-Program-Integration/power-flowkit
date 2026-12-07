"""Outlook: send an email and the new-email trigger."""

from __future__ import annotations

from ..types import Action, Actions, RunAfter
from .base import EVERY_MINUTE, connector


def send_email(to: str, subject: str, body: str, importance: str = "Normal", after: RunAfter | None = None) -> Action:
    """Outlook: send an email (V2). `to` is one or more addresses separated by ";"; `body` is HTML."""
    return connector(
        "shared_office365",
        "SendEmailV2",
        {
            "emailMessage/To": to,
            "emailMessage/Subject": subject,
            "emailMessage/Body": body,
            "emailMessage/Importance": importance,
        },
        after,
    )


def outlook_trigger(folder: str = "Inbox", with_attachment: bool = False) -> Actions:
    """When a new email arrives (V3) in `folder`; with_attachment=True only for emails that have one."""
    trigger = connector(
        "shared_office365",
        "OnNewEmailV3",
        {"folderPath": folder, "fetchOnlyWithAttachment": with_attachment, "importance": "Any"},
        recurrence=EVERY_MINUTE,
    )
    return {"When_a_new_email_arrives": trigger}
