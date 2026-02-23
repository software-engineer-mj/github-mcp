"""PR review comment tools: create, list, and reply to line-level review comments."""

import json

from github_mcp import mcp
from github_mcp.client import github
from github_mcp.validators import VALID_COMMENT_SORTS, VALID_DIRECTIONS, VALID_SIDES, VALID_SUBJECT_TYPES, clamp_page, clamp_per_page, validate_enum
from typing import Annotated

from pydantic import Field


def _format_comment(c: dict) -> dict:
    """Extract the fields we care about from a review comment."""
    return {
        "id": c["id"],
        "user": c.get("user", {}).get("login", ""),
        "body": c.get("body", ""),
        "path": c.get("path", ""),
        "line": c.get("line"),
        "side": c.get("side", ""),
        "commit_id": c.get("commit_id", "")[:7],
        "created_at": c.get("created_at", ""),
        "updated_at": c.get("updated_at", ""),
        "html_url": c.get("html_url", ""),
        "in_reply_to_id": c.get("in_reply_to_id"),
    }


@mcp.tool()
async def list_review_comments(
    owner: Annotated[str, Field(description="Repository owner")],

    repo: Annotated[str, Field(description="Repository name")],

    pull_number: Annotated[int, Field(description="Pull request number")],

    sort: Annotated[str, Field(description="Sort by field (created, updated)")] = "created",
    direction: Annotated[str, Field(description="Sort direction (asc, desc)")] = "desc",
    per_page: Annotated[int, Field(description="Results per page (max 100)")] = 30,
    page: Annotated[int, Field(description="Page number")] = 1,) -> str:
    """List review comments on a pull request.
    """
    validate_enum(sort, VALID_COMMENT_SORTS, "sort")
    validate_enum(direction, VALID_DIRECTIONS, "direction")
    params = {
        "sort": sort,
        "direction": direction,
        "per_page": clamp_per_page(per_page),
        "page": clamp_page(page),
    }
    data = await github.get(f"/repos/{owner}/{repo}/pulls/{pull_number}/comments", params=params)
    comments = [_format_comment(c) for c in data]
    return json.dumps(comments, indent=2, ensure_ascii=False)


@mcp.tool()
async def create_review_comment(
    owner: Annotated[str, Field(description="Repository owner")],

    repo: Annotated[str, Field(description="Repository name")],

    pull_number: Annotated[int, Field(description="Pull request number")],

    body: Annotated[str, Field(description="Comment text")],

    commit_id: Annotated[str, Field(description="SHA of the commit to comment on")],

    path: Annotated[str, Field(description="Relative file path to comment on")],

    line: Annotated[int | None, Field(description="The line number in the diff to comment on (required for line comments)")] = None,
    side: Annotated[str, Field(description="Which side of the diff to comment on (LEFT or RIGHT, default RIGHT)")] = "RIGHT",
    start_line: Annotated[int | None, Field(description="Start line for multi-line comments")] = None,
    start_side: Annotated[str | None, Field(description="Start side for multi-line comments (LEFT or RIGHT)")] = None,
    subject_type: Annotated[str, Field(description="Subject type (line, file)")] = "line",) -> str:
    """Create a review comment on a specific line of a pull request diff.
    """
    validate_enum(subject_type, VALID_SUBJECT_TYPES, "subject_type")
    validate_enum(side, VALID_SIDES, "side")
    if start_side is not None:
        validate_enum(start_side, VALID_SIDES, "start_side")
    payload: dict = {
        "body": body,
        "commit_id": commit_id,
        "path": path,
        "side": side,
        "subject_type": subject_type,
    }
    if line is not None:
        payload["line"] = line
    if start_line is not None:
        payload["start_line"] = start_line
    if start_side is not None:
        payload["start_side"] = start_side

    data = await github.post(f"/repos/{owner}/{repo}/pulls/{pull_number}/comments", json=payload)
    return json.dumps(_format_comment(data), indent=2, ensure_ascii=False)


@mcp.tool()
async def reply_to_review_comment(
    owner: Annotated[str, Field(description="Repository owner")],

    repo: Annotated[str, Field(description="Repository name")],

    pull_number: Annotated[int, Field(description="Pull request number")],

    comment_id: Annotated[int, Field(description="ID of the review comment to reply to")],

    body: Annotated[str, Field(description="Reply text")],
) -> str:
    """Reply to an existing review comment on a pull request.
    """
    data = await github.post(
        f"/repos/{owner}/{repo}/pulls/{pull_number}/comments/{comment_id}/replies",
        json={"body": body},
    )
    return json.dumps(_format_comment(data), indent=2, ensure_ascii=False)
