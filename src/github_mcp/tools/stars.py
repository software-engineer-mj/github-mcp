"""Star tools: list starred repos, star and unstar repositories."""

import json

from github_mcp import mcp
from github_mcp.client import github
from github_mcp.validators import VALID_DIRECTIONS, VALID_STAR_SORTS, clamp_page, clamp_per_page, validate_enum
from typing import Annotated

from pydantic import Field


@mcp.tool()
async def list_starred_repos(
    username: Annotated[str, Field(description="GitHub username (empty for authenticated user)")] = "",
    sort: Annotated[str, Field(description="Sort by (created, updated)")] = "created",
    direction: Annotated[str, Field(description="Sort direction (asc, desc)")] = "desc",
    per_page: Annotated[int, Field(description="Results per page (max 100)")] = 30,
    page: Annotated[int, Field(description="Page number")] = 1,) -> str:
    """List repositories starred by a user or the authenticated user.
    """
    validate_enum(sort, VALID_STAR_SORTS, "sort")
    validate_enum(direction, VALID_DIRECTIONS, "direction")
    params = {"sort": sort, "direction": direction, "per_page": clamp_per_page(per_page), "page": clamp_page(page)}
    path = f"/users/{username}/starred" if username else "/user/starred"
    data = await github.get(path, params=params)
    repos = [
        {
            "full_name": r.get("full_name", ""),
            "description": r.get("description", ""),
            "language": r.get("language", ""),
            "stars": r.get("stargazers_count", 0),
            "html_url": r.get("html_url", ""),
        }
        for r in data
    ]
    return json.dumps(repos, indent=2, ensure_ascii=False)


@mcp.tool()
async def star_repository(
    owner: Annotated[str, Field(description="Repository owner")],
    repo: Annotated[str, Field(description="Repository name")],
) -> str:
    """Star a repository.
    """
    await github.put(f"/user/starred/{owner}/{repo}")
    return json.dumps({"status": "starred", "repo": f"{owner}/{repo}"}, indent=2, ensure_ascii=False)


@mcp.tool()
async def unstar_repository(
    owner: Annotated[str, Field(description="Repository owner")],
    repo: Annotated[str, Field(description="Repository name")],
) -> str:
    """Unstar a repository.
    """
    await github.delete(f"/user/starred/{owner}/{repo}")
    return json.dumps({"status": "unstarred", "repo": f"{owner}/{repo}"}, indent=2, ensure_ascii=False)
