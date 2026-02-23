"""Notification tools: list notifications, mark as read."""

import json

from github_mcp import mcp
from github_mcp.client import github
from github_mcp.validators import clamp_page, clamp_per_page
from typing import Annotated

from pydantic import Field


@mcp.tool()
async def list_notifications(
    all: Annotated[bool, Field(description="Show all notifications (including read ones)")] = False,
    participating: Annotated[bool, Field(description="Only show notifications where you are directly participating")] = False,
    since: Annotated[str | None, Field(description="ISO 8601 date - only notifications updated after this time")] = None,
    per_page: Annotated[int, Field(description="Results per page (max 100)")] = 30,
    page: Annotated[int, Field(description="Page number")] = 1,) -> str:
    """List notifications for the authenticated user.
    """
    params: dict = {
        "all": str(all).lower(),
        "participating": str(participating).lower(),
        "per_page": clamp_per_page(per_page),
        "page": clamp_page(page),
    }
    if since:
        params["since"] = since
    data = await github.get("/notifications", params=params)
    notifications = [
        {
            "id": n["id"],
            "reason": n.get("reason", ""),
            "unread": n.get("unread", False),
            "subject_type": n.get("subject", {}).get("type", ""),
            "subject_title": n.get("subject", {}).get("title", ""),
            "repository": n.get("repository", {}).get("full_name", ""),
            "updated_at": n.get("updated_at", ""),
        }
        for n in data
    ]
    return json.dumps(notifications, indent=2, ensure_ascii=False)


@mcp.tool()
async def mark_notifications_read(
    last_read_at: Annotated[str | None, Field(description="ISO 8601 timestamp - marks notifications read before this time")] = None,
) -> str:
    """Mark all notifications as read.
    """
    payload = {}
    if last_read_at:
        payload["last_read_at"] = last_read_at
    await github.put("/notifications", json=payload)
    return json.dumps({"status": "success", "message": "All notifications marked as read"}, indent=2, ensure_ascii=False)


@mcp.tool()
async def mark_thread_read(
    thread_id: Annotated[str, Field(description="Notification thread ID")],
) -> str:
    """Mark a specific notification thread as read.
    """
    await github.patch(f"/notifications/threads/{thread_id}")
    return json.dumps({"thread_id": thread_id, "status": "read"}, indent=2, ensure_ascii=False)
