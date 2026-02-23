"""Webhook tools: list, create, and delete repository webhooks."""

import json

from github_mcp import mcp
from github_mcp.client import github
from github_mcp.validators import clamp_page, clamp_per_page
from typing import Annotated

from pydantic import Field


@mcp.tool()
async def list_webhooks(
    owner: Annotated[str, Field(description="Repository owner")],

    repo: Annotated[str, Field(description="Repository name")],

    per_page: Annotated[int, Field(description="Results per page (max 100)")] = 30,
    page: Annotated[int, Field(description="Page number")] = 1,) -> str:
    """List webhooks for a repository.
    """
    params = {"per_page": clamp_per_page(per_page), "page": clamp_page(page)}
    data = await github.get(f"/repos/{owner}/{repo}/hooks", params=params)
    hooks = [
        {
            "id": h["id"],
            "name": h.get("name", ""),
            "active": h.get("active", False),
            "events": h.get("events", []),
            "url": h.get("config", {}).get("url", ""),
            "content_type": h.get("config", {}).get("content_type", ""),
            "created_at": h.get("created_at", ""),
            "updated_at": h.get("updated_at", ""),
        }
        for h in data
    ]
    return json.dumps(hooks, indent=2, ensure_ascii=False)


@mcp.tool()
async def create_webhook(
    owner: Annotated[str, Field(description="Repository owner")],

    repo: Annotated[str, Field(description="Repository name")],

    url: Annotated[str, Field(description="Payload URL for the webhook")],

    events: Annotated[list[str] | None, Field(description="List of events to trigger the webhook (e.g. ['push', 'pull_request']). Defaults to ['push']")] = None,
    content_type: Annotated[str, Field(description="Content type (json or form)")] = "json",
    secret: Annotated[str | None, Field(description="Webhook secret for signature verification")] = None,
    active: Annotated[bool, Field(description="Whether the webhook is active")] = True,) -> str:
    """Create a webhook for a repository.
    """
    config: dict = {"url": url, "content_type": content_type}
    if secret:
        config["secret"] = secret

    payload: dict = {
        "name": "web",
        "config": config,
        "events": events or ["push"],
        "active": active,
    }
    data = await github.post(f"/repos/{owner}/{repo}/hooks", json=payload)
    return json.dumps(
        {
            "id": data["id"],
            "active": data.get("active", False),
            "events": data.get("events", []),
            "url": data.get("config", {}).get("url", ""),
        },
        indent=2,
        ensure_ascii=False,
    )


@mcp.tool()
async def delete_webhook(
    owner: Annotated[str, Field(description="Repository owner")],
    repo: Annotated[str, Field(description="Repository name")],
    hook_id: Annotated[int, Field(description="Webhook ID")],
) -> str:
    """Delete a webhook from a repository.
    """
    await github.delete(f"/repos/{owner}/{repo}/hooks/{hook_id}")
    return json.dumps(
        {"hook_id": hook_id, "status": "deleted"},
        indent=2,
        ensure_ascii=False,
    )
