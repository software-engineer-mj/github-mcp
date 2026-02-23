"""Pull request tools: list, get, create, update, merge PRs; view files and commits."""

import json

from github_mcp import mcp
from github_mcp.client import github
from typing import Annotated

from pydantic import Field

from github_mcp.validators import (
    VALID_DIRECTIONS,
    VALID_MERGE_METHODS,
    VALID_PR_SORTS,
    VALID_STATES,
    clamp_page,
    clamp_per_page,
    validate_enum,
)


@mcp.tool()
async def list_pull_requests(
    owner: Annotated[str, Field(description="Repository owner")],

    repo: Annotated[str, Field(description="Repository name")],

    state: Annotated[str, Field(description="PR state (open, closed, all)")] = "open",
    sort: Annotated[str, Field(description="Sort by (created, updated, popularity, long-running)")] = "created",
    direction: Annotated[str, Field(description="Sort direction (asc, desc)")] = "desc",
    base: Annotated[str | None, Field(description="Filter by base branch name")] = None,
    head: Annotated[str | None, Field(description="Filter by head branch (format: user:branch)")] = None,
    per_page: Annotated[int, Field(description="Results per page (max 100)")] = 30,
    page: Annotated[int, Field(description="Page number")] = 1,) -> str:
    """List pull requests in a repository.
    """
    validate_enum(state, VALID_STATES, "state")
    validate_enum(sort, VALID_PR_SORTS, "sort")
    validate_enum(direction, VALID_DIRECTIONS, "direction")
    params: dict = {
        "state": state,
        "sort": sort,
        "direction": direction,
        "per_page": clamp_per_page(per_page),
        "page": clamp_page(page),
    }
    if base:
        params["base"] = base
    if head:
        params["head"] = head
    data = await github.get(f"/repos/{owner}/{repo}/pulls", params=params)
    prs = [
        {
            "number": pr["number"],
            "title": pr["title"],
            "state": pr["state"],
            "author": pr.get("user", {}).get("login", ""),
            "head": pr.get("head", {}).get("ref", ""),
            "base": pr.get("base", {}).get("ref", ""),
            "draft": pr.get("draft", False),
            "created_at": pr.get("created_at", ""),
            "updated_at": pr.get("updated_at", ""),
            "html_url": pr.get("html_url", ""),
        }
        for pr in data
    ]
    return json.dumps(prs, indent=2, ensure_ascii=False)


@mcp.tool()
async def get_pull_request(
    owner: Annotated[str, Field(description="Repository owner")],
    repo: Annotated[str, Field(description="Repository name")],
    pull_number: Annotated[int, Field(description="Pull request number")],
) -> str:
    """Get detailed information about a pull request.
    """
    data = await github.get(f"/repos/{owner}/{repo}/pulls/{pull_number}")
    info = {
        "number": data["number"],
        "title": data["title"],
        "state": data["state"],
        "body": data.get("body", ""),
        "author": data.get("user", {}).get("login", ""),
        "head": data.get("head", {}).get("ref", ""),
        "base": data.get("base", {}).get("ref", ""),
        "draft": data.get("draft", False),
        "mergeable": data.get("mergeable"),
        "merged": data.get("merged", False),
        "merge_commit_sha": data.get("merge_commit_sha"),
        "additions": data.get("additions", 0),
        "deletions": data.get("deletions", 0),
        "changed_files": data.get("changed_files", 0),
        "comments": data.get("comments", 0),
        "review_comments": data.get("review_comments", 0),
        "created_at": data.get("created_at", ""),
        "updated_at": data.get("updated_at", ""),
        "merged_at": data.get("merged_at"),
        "html_url": data.get("html_url", ""),
    }
    return json.dumps(info, indent=2, ensure_ascii=False)


@mcp.tool()
async def create_pull_request(
    owner: Annotated[str, Field(description="Repository owner")],

    repo: Annotated[str, Field(description="Repository name")],

    title: Annotated[str, Field(description="PR title")],

    head: Annotated[str, Field(description="The branch that contains the changes (format: branch or user:branch for cross-repo)")],

    base: Annotated[str, Field(description="The branch to merge into")],

    body: Annotated[str, Field(description="PR description (markdown supported)")] = "",
    draft: Annotated[bool, Field(description="Create as draft PR")] = False,) -> str:
    """Create a new pull request.
    """
    payload = {
        "title": title,
        "head": head,
        "base": base,
        "body": body,
        "draft": draft,
    }
    data = await github.post(f"/repos/{owner}/{repo}/pulls", json=payload)
    return json.dumps(
        {
            "number": data["number"],
            "title": data["title"],
            "html_url": data["html_url"],
            "state": data["state"],
        },
        indent=2,
        ensure_ascii=False,
    )


@mcp.tool()
async def update_pull_request(
    owner: Annotated[str, Field(description="Repository owner")],

    repo: Annotated[str, Field(description="Repository name")],

    pull_number: Annotated[int, Field(description="Pull request number")],

    title: Annotated[str | None, Field(description="New title")] = None,
    body: Annotated[str | None, Field(description="New body")] = None,
    state: Annotated[str | None, Field(description="New state (open, closed)")] = None,
    base: Annotated[str | None, Field(description="New base branch")] = None,) -> str:
    """Update a pull request.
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
    if base is not None:
        payload["base"] = base
    data = await github.patch(f"/repos/{owner}/{repo}/pulls/{pull_number}", json=payload)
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
async def merge_pull_request(
    owner: Annotated[str, Field(description="Repository owner")],

    repo: Annotated[str, Field(description="Repository name")],

    pull_number: Annotated[int, Field(description="Pull request number")],

    commit_title: Annotated[str | None, Field(description="Title for the merge commit")] = None,
    commit_message: Annotated[str | None, Field(description="Message for the merge commit")] = None,
    merge_method: Annotated[str, Field(description="Merge method (merge, squash, rebase)")] = "merge",) -> str:
    """Merge a pull request.
    """
    validate_enum(merge_method, VALID_MERGE_METHODS, "merge_method")
    payload: dict = {"merge_method": merge_method}
    if commit_title:
        payload["commit_title"] = commit_title
    if commit_message:
        payload["commit_message"] = commit_message
    data = await github.put(f"/repos/{owner}/{repo}/pulls/{pull_number}/merge", json=payload)
    return json.dumps(
        {
            "merged": data.get("merged", False),
            "message": data.get("message", ""),
            "sha": data.get("sha", ""),
        },
        indent=2,
        ensure_ascii=False,
    )


@mcp.tool()
async def list_pr_files(
    owner: Annotated[str, Field(description="Repository owner")],

    repo: Annotated[str, Field(description="Repository name")],

    pull_number: Annotated[int, Field(description="Pull request number")],

    per_page: Annotated[int, Field(description="Results per page (max 100)")] = 30,
    page: Annotated[int, Field(description="Page number")] = 1,) -> str:
    """List files changed in a pull request.
    """
    params = {"per_page": clamp_per_page(per_page), "page": clamp_page(page)}
    data = await github.get(f"/repos/{owner}/{repo}/pulls/{pull_number}/files", params=params)
    files = [
        {
            "filename": f["filename"],
            "status": f["status"],
            "additions": f["additions"],
            "deletions": f["deletions"],
            "changes": f["changes"],
            "patch": f.get("patch", "")[:500],
        }
        for f in data
    ]
    return json.dumps(files, indent=2, ensure_ascii=False)


@mcp.tool()
async def list_pr_commits(
    owner: Annotated[str, Field(description="Repository owner")],

    repo: Annotated[str, Field(description="Repository name")],

    pull_number: Annotated[int, Field(description="Pull request number")],

    per_page: Annotated[int, Field(description="Results per page (max 100)")] = 30,
    page: Annotated[int, Field(description="Page number")] = 1,) -> str:
    """List commits in a pull request.
    """
    params = {"per_page": clamp_per_page(per_page), "page": clamp_page(page)}
    data = await github.get(f"/repos/{owner}/{repo}/pulls/{pull_number}/commits", params=params)
    commits = [
        {
            "sha": c.get("sha", "")[:7],
            "message": c.get("commit", {}).get("message", "").split("\n")[0],
            "author": c.get("commit", {}).get("author", {}).get("name", ""),
            "date": c.get("commit", {}).get("author", {}).get("date", ""),
        }
        for c in data
    ]
    return json.dumps(commits, indent=2, ensure_ascii=False)


@mcp.tool()
async def update_pull_request_branch(
    owner: Annotated[str, Field(description="Repository owner")],

    repo: Annotated[str, Field(description="Repository name")],

    pull_number: Annotated[int, Field(description="Pull request number")],

    expected_head_sha: Annotated[str | None, Field(description="The expected SHA of the pull request's HEAD ref (for optimistic locking)")] = None,) -> str:
    """Update a pull request branch with the latest changes from the base branch.
    This is equivalent to pressing the 'Update branch' button on GitHub.
    """
    payload: dict = {}
    if expected_head_sha:
        payload["expected_head_sha"] = expected_head_sha
    data = await github.put(
        f"/repos/{owner}/{repo}/pulls/{pull_number}/update-branch",
        json=payload,
    )
    return json.dumps(
        {
            "message": data.get("message", ""),
            "url": data.get("url", ""),
        },
        indent=2,
        ensure_ascii=False,
    )
