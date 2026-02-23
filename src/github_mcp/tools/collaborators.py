"""Collaborator tools: list, add, and remove repository collaborators."""

import json
from typing import Annotated

from pydantic import Field

from github_mcp import mcp
from github_mcp.client import github
from github_mcp.validators import (
    VALID_COLLAB_AFFILIATIONS,
    VALID_COLLAB_PERMISSIONS,
    clamp_page,
    clamp_per_page,
    validate_enum,
)


@mcp.tool()
async def list_collaborators(
    owner: Annotated[str, Field(description="Repository owner")],
    repo: Annotated[str, Field(description="Repository name")],
    affiliation: Annotated[str, Field(description="Filter by affiliation (outside, direct, all)")] = "all",
    per_page: Annotated[int, Field(description="Results per page (max 100)")] = 30,
    page: Annotated[int, Field(description="Page number")] = 1,
) -> str:
    """List collaborators of a repository."""
    validate_enum(affiliation, VALID_COLLAB_AFFILIATIONS, "affiliation")
    params = {"affiliation": affiliation, "per_page": clamp_per_page(per_page), "page": clamp_page(page)}
    data = await github.get(f"/repos/{owner}/{repo}/collaborators", params=params)
    collabs = [
        {
            "login": c.get("login", ""),
            "type": c.get("type", ""),
            "permissions": c.get("permissions", {}),
            "html_url": c.get("html_url", ""),
        }
        for c in data
    ]
    return json.dumps(collabs, indent=2, ensure_ascii=False)


@mcp.tool()
async def add_collaborator(
    owner: Annotated[str, Field(description="Repository owner")],
    repo: Annotated[str, Field(description="Repository name")],
    username: Annotated[str, Field(description="GitHub username to add")],
    permission: Annotated[str, Field(description="Permission level (pull, triage, push, maintain, admin)")] = "push",
) -> str:
    """Add a collaborator to a repository."""
    validate_enum(permission, VALID_COLLAB_PERMISSIONS, "permission")
    await github.put(
        f"/repos/{owner}/{repo}/collaborators/{username}",
        json={"permission": permission},
    )
    return json.dumps(
        {
            "username": username,
            "permission": permission,
            "status": "invitation sent",
        },
        indent=2,
        ensure_ascii=False,
    )


@mcp.tool()
async def remove_collaborator(
    owner: Annotated[str, Field(description="Repository owner")],
    repo: Annotated[str, Field(description="Repository name")],
    username: Annotated[str, Field(description="GitHub username to remove")],
) -> str:
    """Remove a collaborator from a repository."""
    await github.delete(f"/repos/{owner}/{repo}/collaborators/{username}")
    return json.dumps({"username": username, "status": "removed"}, indent=2, ensure_ascii=False)
