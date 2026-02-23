"""Repository tools: list, get, create, fork repos; list commits; get file contents."""

import base64
import json

from github_mcp import mcp
from github_mcp.client import github
from typing import Annotated

from pydantic import Field

from github_mcp.validators import (
    VALID_REPO_SORTS,
    VALID_REPO_TYPES,
    clamp_page,
    clamp_per_page,
    validate_enum,
)


@mcp.tool()
async def list_repositories(
    owner: Annotated[str, Field(description="GitHub username or organization name")],

    type: Annotated[str, Field(description="Type of repos (all, owner, member, public, private, forks, sources)")] = "all",
    sort: Annotated[str, Field(description="Sort by (created, updated, pushed, full_name)")] = "updated",
    per_page: Annotated[int, Field(description="Results per page (max 100)")] = 30,
    page: Annotated[int, Field(description="Page number")] = 1,) -> str:
    """List repositories for a user or organization.
    """
    validate_enum(type, VALID_REPO_TYPES, "type")
    validate_enum(sort, VALID_REPO_SORTS, "sort")
    params = {"type": type, "sort": sort, "per_page": clamp_per_page(per_page), "page": clamp_page(page)}
    data = await github.get(f"/users/{owner}/repos", params=params)
    repos = [
        {
            "full_name": r["full_name"],
            "description": r.get("description", ""),
            "language": r.get("language", ""),
            "stars": r.get("stargazers_count", 0),
            "forks": r.get("forks_count", 0),
            "private": r.get("private", False),
            "updated_at": r.get("updated_at", ""),
            "html_url": r.get("html_url", ""),
        }
        for r in data
    ]
    return json.dumps(repos, indent=2, ensure_ascii=False)


@mcp.tool()
async def get_repository(
    owner: Annotated[str, Field(description="Repository owner")],
    repo: Annotated[str, Field(description="Repository name")],
) -> str:
    """Get detailed information about a repository.
    """
    data = await github.get(f"/repos/{owner}/{repo}")
    info = {
        "full_name": data.get("full_name", ""),
        "description": data.get("description", ""),
        "language": data.get("language", ""),
        "stars": data.get("stargazers_count", 0),
        "forks": data.get("forks_count", 0),
        "open_issues": data.get("open_issues_count", 0),
        "watchers": data.get("watchers_count", 0),
        "private": data.get("private", False),
        "default_branch": data.get("default_branch", ""),
        "created_at": data.get("created_at", ""),
        "updated_at": data.get("updated_at", ""),
        "html_url": data.get("html_url", ""),
        "clone_url": data.get("clone_url", ""),
        "topics": data.get("topics", []),
        "license": data.get("license", {}).get("spdx_id", "None") if data.get("license") else "None",
    }
    return json.dumps(info, indent=2, ensure_ascii=False)


@mcp.tool()
async def create_repository(
    name: Annotated[str, Field(description="Repository name")],

    description: Annotated[str, Field(description="Repository description")] = "",
    private: Annotated[bool, Field(description="Whether the repository is private")] = False,
    auto_init: Annotated[bool, Field(description="Initialize with a README")] = True,) -> str:
    """Create a new repository for the authenticated user.
    """
    body = {
        "name": name,
        "description": description,
        "private": private,
        "auto_init": auto_init,
    }
    data = await github.post("/user/repos", json=body)
    return json.dumps(
        {
            "full_name": data["full_name"],
            "html_url": data["html_url"],
            "clone_url": data["clone_url"],
            "private": data["private"],
        },
        indent=2,
        ensure_ascii=False,
    )


@mcp.tool()
async def fork_repository(
    owner: Annotated[str, Field(description="Repository owner")],

    repo: Annotated[str, Field(description="Repository name")],

    organization: Annotated[str | None, Field(description="Optional organization to fork into")] = None,) -> str:
    """Fork a repository.
    """
    body = {}
    if organization:
        body["organization"] = organization
    data = await github.post(f"/repos/{owner}/{repo}/forks", json=body)
    return json.dumps(
        {
            "full_name": data["full_name"],
            "html_url": data["html_url"],
            "clone_url": data["clone_url"],
        },
        indent=2,
        ensure_ascii=False,
    )


@mcp.tool()
async def list_commits(
    owner: Annotated[str, Field(description="Repository owner")],

    repo: Annotated[str, Field(description="Repository name")],

    sha: Annotated[str | None, Field(description="Branch name or commit SHA to start from")] = None,
    author: Annotated[str | None, Field(description="Filter by author (GitHub username or email)")] = None,
    since: Annotated[str | None, Field(description="ISO 8601 date - only commits after this date")] = None,
    until: Annotated[str | None, Field(description="ISO 8601 date - only commits before this date")] = None,
    per_page: Annotated[int, Field(description="Results per page (max 100)")] = 30,
    page: Annotated[int, Field(description="Page number")] = 1,) -> str:
    """List commits in a repository.
    """
    params: dict = {"per_page": clamp_per_page(per_page), "page": clamp_page(page)}
    if sha:
        params["sha"] = sha
    if author:
        params["author"] = author
    if since:
        params["since"] = since
    if until:
        params["until"] = until
    data = await github.get(f"/repos/{owner}/{repo}/commits", params=params)
    commits = [
        {
            "sha": c.get("sha", "")[:7],
            "message": c.get("commit", {}).get("message", "").split("\n")[0],
            "author": c.get("commit", {}).get("author", {}).get("name", ""),
            "date": c.get("commit", {}).get("author", {}).get("date", ""),
            "html_url": c.get("html_url", ""),
        }
        for c in data
    ]
    return json.dumps(commits, indent=2, ensure_ascii=False)


@mcp.tool()
async def get_file_contents(
    owner: Annotated[str, Field(description="Repository owner")],

    repo: Annotated[str, Field(description="Repository name")],

    path: Annotated[str, Field(description="File path in the repository")],

    ref: Annotated[str | None, Field(description="Branch name, tag, or commit SHA (defaults to default branch)")] = None,) -> str:
    """Get the contents of a file or directory listing in a repository.
    Returns JSON with a 'type' field ('file' or 'directory') for consistent parsing.
    """
    params = {}
    if ref:
        params["ref"] = ref
    data = await github.get(f"/repos/{owner}/{repo}/contents/{path}", params=params)

    if isinstance(data, list):
        result = {
            "type": "directory",
            "path": path,
            "entries": [
                {"name": e.get("name", ""), "type": e.get("type", ""), "path": e.get("path", "")} for e in data
            ],
        }
        return json.dumps(result, indent=2, ensure_ascii=False)

    if data.get("encoding") == "base64" and data.get("content"):
        content = base64.b64decode(data["content"]).decode("utf-8", errors="replace")
        result = {
            "type": "file",
            "path": data.get("path", path),
            "size": data.get("size", 0),
            "content": content,
            "html_url": data.get("html_url", ""),
        }
        return json.dumps(result, indent=2, ensure_ascii=False)

    return json.dumps(
        {
            "type": "file",
            "path": data.get("name", ""),
            "size": data.get("size", 0),
            "html_url": data.get("html_url", ""),
            "content": None,
        },
        indent=2,
        ensure_ascii=False,
    )


@mcp.tool()
async def get_commit(
    owner: Annotated[str, Field(description="Repository owner")],
    repo: Annotated[str, Field(description="Repository name")],
    ref: Annotated[str, Field(description="Commit SHA, branch name, or tag")],
) -> str:
    """Get details of a specific commit including stats and changed files.
    """
    data = await github.get(f"/repos/{owner}/{repo}/commits/{ref}")
    info = {
        "sha": data.get("sha", ""),
        "message": data.get("commit", {}).get("message", ""),
        "author": {
            "name": data.get("commit", {}).get("author", {}).get("name", ""),
            "email": data.get("commit", {}).get("author", {}).get("email", ""),
            "date": data.get("commit", {}).get("author", {}).get("date", ""),
        },
        "committer": {
            "name": data.get("commit", {}).get("committer", {}).get("name", ""),
            "date": data.get("commit", {}).get("committer", {}).get("date", ""),
        },
        "stats": {
            "additions": data.get("stats", {}).get("additions", 0),
            "deletions": data.get("stats", {}).get("deletions", 0),
            "total": data.get("stats", {}).get("total", 0),
        },
        "files": [
            {
                "filename": f.get("filename", ""),
                "status": f.get("status", ""),
                "additions": f.get("additions", 0),
                "deletions": f.get("deletions", 0),
                "changes": f.get("changes", 0),
                "patch": f.get("patch", "")[:500],
            }
            for f in data.get("files", [])
        ],
        "html_url": data.get("html_url", ""),
        "parents": [p.get("sha", "")[:7] for p in data.get("parents", [])],
    }
    return json.dumps(info, indent=2, ensure_ascii=False)
