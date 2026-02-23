"""Branch tools: list, create, and delete branches."""

import json

from github_mcp import mcp
from github_mcp.client import github
from github_mcp.validators import clamp_page, clamp_per_page
from typing import Annotated

from pydantic import Field


@mcp.tool()
async def list_branches(
    owner: Annotated[str, Field(description="Repository owner")],

    repo: Annotated[str, Field(description="Repository name")],

    protected: Annotated[bool | None, Field(description="Filter by protected status")] = None,
    per_page: Annotated[int, Field(description="Results per page (max 100)")] = 30,
    page: Annotated[int, Field(description="Page number")] = 1,) -> str:
    """List branches in a repository.
    """
    params: dict = {"per_page": clamp_per_page(per_page), "page": clamp_page(page)}
    if protected is not None:
        params["protected"] = str(protected).lower()
    data = await github.get(f"/repos/{owner}/{repo}/branches", params=params)
    branches = [
        {
            "name": b.get("name", ""),
            "sha": b.get("commit", {}).get("sha", "")[:7],
            "protected": b.get("protected", False),
        }
        for b in data
    ]
    return json.dumps(branches, indent=2, ensure_ascii=False)


@mcp.tool()
async def create_branch(
    owner: Annotated[str, Field(description="Repository owner")],

    repo: Annotated[str, Field(description="Repository name")],

    branch_name: Annotated[str, Field(description="Name for the new branch")],

    from_branch: Annotated[str | None, Field(description="Source branch name (defaults to the repo's default branch)")] = None,) -> str:
    """Create a new branch in a repository.
    """
    # Get the SHA of the source branch
    if from_branch:
        source = await github.get(f"/repos/{owner}/{repo}/branches/{from_branch}")
    else:
        repo_data = await github.get(f"/repos/{owner}/{repo}")
        source = await github.get(f"/repos/{owner}/{repo}/branches/{repo_data['default_branch']}")

    sha = source["commit"]["sha"]

    data = await github.post(
        f"/repos/{owner}/{repo}/git/refs",
        json={"ref": f"refs/heads/{branch_name}", "sha": sha},
    )
    return json.dumps(
        {
            "branch": branch_name,
            "sha": data["object"]["sha"][:7],
            "status": "created",
        },
        indent=2,
        ensure_ascii=False,
    )


@mcp.tool()
async def delete_branch(
    owner: Annotated[str, Field(description="Repository owner")],
    repo: Annotated[str, Field(description="Repository name")],
    branch: Annotated[str, Field(description="Branch name to delete")],
) -> str:
    """Delete a branch from a repository.
    """
    await github.delete(f"/repos/{owner}/{repo}/git/refs/heads/{branch}")
    return json.dumps(
        {"branch": branch, "status": "deleted"},
        indent=2,
        ensure_ascii=False,
    )
