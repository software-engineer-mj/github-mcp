"""PR review tools: create and list pull request reviews."""

import json

from github_mcp import mcp
from github_mcp.client import github
from github_mcp.validators import VALID_REVIEW_EVENTS, clamp_page, clamp_per_page, validate_enum
from typing import Annotated

from pydantic import Field


@mcp.tool()
async def create_pr_review(
    owner: Annotated[str, Field(description="Repository owner")],

    repo: Annotated[str, Field(description="Repository name")],

    pull_number: Annotated[int, Field(description="Pull request number")],

    event: Annotated[str, Field(description="Review action (APPROVE, REQUEST_CHANGES, COMMENT)")],

    body: Annotated[str | None, Field(description="Review comment body (required for REQUEST_CHANGES and COMMENT)")] = None,) -> str:
    """Create a review on a pull request.
    """
    validate_enum(event, VALID_REVIEW_EVENTS, "event")
    payload: dict = {"event": event}
    if body:
        payload["body"] = body

    data = await github.post(f"/repos/{owner}/{repo}/pulls/{pull_number}/reviews", json=payload)
    return json.dumps(
        {
            "id": data["id"],
            "state": data["state"],
            "body": data.get("body", ""),
            "html_url": data["html_url"],
            "user": data.get("user", {}).get("login", ""),
        },
        indent=2,
        ensure_ascii=False,
    )


@mcp.tool()
async def list_pr_reviews(
    owner: Annotated[str, Field(description="Repository owner")],

    repo: Annotated[str, Field(description="Repository name")],

    pull_number: Annotated[int, Field(description="Pull request number")],

    per_page: Annotated[int, Field(description="Results per page (max 100)")] = 30,
    page: Annotated[int, Field(description="Page number")] = 1,) -> str:
    """List reviews on a pull request.
    """
    params = {"per_page": clamp_per_page(per_page), "page": clamp_page(page)}
    data = await github.get(f"/repos/{owner}/{repo}/pulls/{pull_number}/reviews", params=params)
    reviews = [
        {
            "id": r["id"],
            "user": r.get("user", {}).get("login", ""),
            "state": r["state"],
            "body": r.get("body", ""),
            "submitted_at": r.get("submitted_at"),
            "html_url": r.get("html_url", ""),
        }
        for r in data
    ]
    return json.dumps(reviews, indent=2, ensure_ascii=False)
