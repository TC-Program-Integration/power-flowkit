"""Approvals: start an approval, and wait for it (together or in two steps)."""

from __future__ import annotations

from ..types import Action, Json, RunAfter
from .base import connector


def start_and_wait_for_approval(
    title: str,
    assigned_to: str,
    details: str | None = None,
    approval_type: str = "Basic",
    item_link: str | None = None,
    after: RunAfter | None = None,
) -> Action:
    """Approvals: start an approval and wait for it to finish (StartAndWaitForAnApproval).

    `assigned_to` is one or more emails or user ids separated by ";". `approval_type` is the designer's type, such as
    "Basic" (approve or reject) or "CustomResponse" (see create_approval for its response options).
    Read the answer with @body('<this action>')?['outcome'].
    """
    parameters: dict[str, Json] = {"approvalType": approval_type, "title": title, "assignedTo": assigned_to}
    for key, value in (("details", details), ("itemLink", item_link)):
        if value is not None:
            parameters[key] = value
    return connector("shared_approvals", "StartAndWaitForAnApproval", parameters, after)


def create_approval(
    title: str,
    assigned_to: str,
    details: str | None = None,
    approval_type: str = "Basic",
    item_link: str | None = None,
    item_link_description: str | None = None,
    response_options: list[str] | None = None,
    after: RunAfter | None = None,
) -> Action:
    """Approvals: create an approval without waiting (CreateAnApproval); follow it with wait_for_approval().

    `response_options` (for approval_type "CustomResponse") lists the answers, for example ["Approve", "Reject"].
    """
    parameters: dict[str, Json] = {
        "approvalType": approval_type,
        "ApprovalCreationInput/title": title,
        "ApprovalCreationInput/assignedTo": assigned_to,
    }
    for key, value in (
        ("details", details),
        ("itemLink", item_link),
        ("itemLinkDescription", item_link_description),
        ("responseOptions", response_options),
    ):
        if value is not None:
            parameters[f"ApprovalCreationInput/{key}"] = value
    return connector("shared_approvals", "CreateAnApproval", parameters, after)


def wait_for_approval(create_action: str, after: RunAfter | None = None) -> Action:
    """Approvals: wait for the approval made by the action named `create_action` (WaitForAnApproval)."""
    return connector(
        "shared_approvals", "WaitForAnApproval", {"approvalName": f"@body('{create_action}')?['name']"}, after
    )
