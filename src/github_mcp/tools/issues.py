"""Issue tools: list, get, create, update issues; manage comments."""

import json

from github_mcp import mcp
from github_mcp.client import github
from typing import Annotated

from pydantic import Field

from github_mcp.validators import (
    VALID_DIRECTIONS,
    VALID_ISSUE_SORTS,
    VALID_STATES,
    clamp_page,
    clamp_per_page,
    validate_enum,
)


@mcp.tool()
async def list_issues(
    owner: Annotated[str, Field(description="Repository owner")],

    repo: Annotated[str, Field(description="Repository name")],

    state: Annotated[str, Field(description="Issue state (open, closed, all)")] = "open",
    labels: Annotated[str | None, Field(description="Comma-separated label names")] = None,
    assignee: Annotated[str | None, Field(description="Filter by assignee username")] = None,
    sort: Annotated[str, Field(description="Sort by (created, updated, comments)")] = "created",
    direction: Annotated[str, Field(description="Sort direction (asc, desc)")] = "desc",
    per_page: Annotated[int, Field(description="Results per page (max 100)")] = 30,
    page: Annotated[int, Field(description="Page number")] = 1,) -> str:
    """List issues in a repository.
    """
    validate_enum(state, VALID_STATES, "state")
    validate_enum(sort, VALID_ISSUE_SORTS, "sort")
    validate_enum(direction, VALID_DIRECTIONS, "direction")
    params: dict = {
        "state": state,
        "sort": sort,
        "direction": direction,
        "per_page": clamp_per_page(per_page),
        "page": clamp_page(page),
    }
    if labels:
        params["labels"] = labels
    if assignee:
        params["assignee"] = assignee
    data = await github.get(f"/repos/{owner}/{repo}/issues", params=params)
    # Filter out pull requests (GitHub API returns PRs in issues endpoint)
    issues = [
        {
            "number": i["number"],
            "title": i["title"],
            "state": i["state"],
            "author": i.get("user", {}).get("login", ""),
            "labels": [la["name"] for la in i.get("labels", [])],
            "assignees": [a["login"] for a in i.get("assignees", [])],
            "comments": i.get("comments", 0),
            "created_at": i.get("created_at", ""),
            "updated_at": i.get("updated_at", ""),
            "html_url": i.get("html_url", ""),
        }
        for i in data
        if "pull_request" not in i
    ]
    return json.dumps(issues, indent=2, ensure_ascii=False)


@mcp.tool()
async def get_issue(
    owner: Annotated[str, Field(description="Repository owner")],
    repo: Annotated[str, Field(description="Repository name")],
    issue_number: Annotated[int, Field(description="Issue number")],
) -> str:
    """Get detailed information about a specific issue.
    """
    data = await github.get(f"/repos/{owner}/{repo}/issues/{issue_number}")
    info = {
        "number": data["number"],
        "title": data["title"],
        "state": data["state"],
        "body": data.get("body", ""),
        "author": data.get("user", {}).get("login", ""),
        "labels": [la["name"] for la in data.get("labels", [])],
        "assignees": [a["login"] for a in data.get("assignees", [])],
        "milestone": data.get("milestone", {}).get("title") if data.get("milestone") else None,
        "comments": data.get("comments", 0),
        "created_at": data.get("created_at", ""),
        "updated_at": data.get("updated_at", ""),
        "closed_at": data.get("closed_at"),
        "html_url": data.get("html_url", ""),
    }
    return json.dumps(info, indent=2, ensure_ascii=False)


@mcp.tool()
async def create_issue(
    owner: Annotated[str, Field(description="Repository owner")],

    repo: Annotated[str, Field(description="Repository name")],

    title: Annotated[str, Field(description="Issue title")],

    body: Annotated[str, Field(description="Issue body (markdown supported)")] = "",
    labels: Annotated[list[str] | None, Field(description="List of label names")] = None,
    assignees: Annotated[list[str] | None, Field(description="List of usernames to assign")] = None,) -> str:
    """Create a new issue in a repository.
    """
    payload: dict = {"title": title, "body": body}
    if labels:
        payload["labels"] = labels
    if assignees:
        payload["assignees"] = assignees
    data = await github.post(f"/repos/{owner}/{repo}/issues", json=payload)
    return json.dumps(
        {
            "number": data["number"],
            "title": data["title"],
            "html_url": data["html_url"],
        },
        indent=2,
        ensure_ascii=False,
    )


@mcp.tool()
async def update_issue(
    owner: Annotated[str, Field(description="Repository owner")],

    repo: Annotated[str, Field(description="Repository name")],

    issue_number: Annotated[int, Field(description="Issue number")],

    title: Annotated[str | None, Field(description="New title")] = None,
    body: Annotated[str | None, Field(description="New body")] = None,
    state: Annotated[str | None, Field(description="New state (open, closed)")] = None,
    labels: Annotated[list[str] | None, Field(description="New list of labels (replaces existing)")] = None,
    assignees: Annotated[list[str] | None, Field(description="New list of assignees (replaces existing)")] = None,) -> str:
    """Update an existing issue.
    """
    if state is not None:
        validate_enum(state, {"open", "closed"}, "state")
    payload: dict = {}
    if title is not None:
        payload["title"] = title
    if body is not None:
        payload["body"] = body
    if state is not None:
        payload["state"] = state
    if labels is not None:
        payload["labels"] = labels
    if assignees is not None:
        payload["assignees"] = assignees
    data = await github.patch(f"/repos/{owner}/{repo}/issues/{issue_number}", json=payload)
    return json.dumps(
        {
            "number": data["number"],
            "title": data["title"],
            "state": data["state"],
            "html_url": data["html_url"],
        },
        indent=2,
        ensure_ascii=False,
    )


@mcp.tool()
async def list_issue_comments(
    owner: Annotated[str, Field(description="Repository owner")],

    repo: Annotated[str, Field(description="Repository name")],

    issue_number: Annotated[int, Field(description="Issue number")],

    per_page: Annotated[int, Field(description="Results per page (max 100)")] = 30,
    page: Annotated[int, Field(description="Page number")] = 1,) -> str:
    """List comments on an issue.
    """
    params = {"per_page": clamp_per_page(per_page), "page": clamp_page(page)}
    data = await github.get(f"/repos/{owner}/{repo}/issues/{issue_number}/comments", params=params)
    comments = [
        {
            "id": c["id"],
            "author": c.get("user", {}).get("login", ""),
            "body": c.get("body", ""),
            "created_at": c.get("created_at", ""),
            "updated_at": c.get("updated_at", ""),
            "html_url": c.get("html_url", ""),
        }
        for c in data
    ]
    return json.dumps(comments, indent=2, ensure_ascii=False)


@mcp.tool()
async def create_issue_comment(
    owner: Annotated[str, Field(description="Repository owner")],

    repo: Annotated[str, Field(description="Repository name")],

    issue_number: Annotated[int, Field(description="Issue number")],

    body: Annotated[str, Field(description="Comment body (markdown supported)")],
) -> str:
    """Add a comment to an issue.
    """
    data = await github.post(
        f"/repos/{owner}/{repo}/issues/{issue_number}/comments",
        json={"body": body},
    )
    return json.dumps(
        {
            "id": data["id"],
            "html_url": data["html_url"],
            "body": data.get("body", "")[:200],
        },
        indent=2,
        ensure_ascii=False,
    )
