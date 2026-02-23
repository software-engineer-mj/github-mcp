"""Search tools: search repositories, code, issues/PRs, and users across GitHub."""

import json

from github_mcp import mcp
from github_mcp.client import github
from github_mcp.validators import VALID_DIRECTIONS, clamp_page, clamp_per_page, validate_enum
from typing import Annotated

from pydantic import Field


@mcp.tool()
async def search_repositories(
    query: Annotated[str, Field(description="Search query (e.g. 'language:python stars:>1000', 'fastapi topic:api')")],

    sort: Annotated[str, Field(description="Sort by (best-match, stars, forks, help-wanted-issues, updated)")] = "best-match",
    order: Annotated[str, Field(description="Sort order (asc, desc)")] = "desc",
    per_page: Annotated[int, Field(description="Results per page (max 100)")] = 20,
    page: Annotated[int, Field(description="Page number")] = 1,) -> str:
    """Search GitHub repositories.
    """
    validate_enum(order, VALID_DIRECTIONS, "order")
    params: dict = {"q": query, "per_page": clamp_per_page(per_page), "page": clamp_page(page)}
    if sort != "best-match":
        params["sort"] = sort
    params["order"] = order
    data = await github.get("/search/repositories", params=params)
    results = {
        "total_count": data.get("total_count", 0),
        "items": [
            {
                "full_name": r.get("full_name", ""),
                "description": r.get("description", ""),
                "language": r.get("language", ""),
                "stars": r.get("stargazers_count", 0),
                "forks": r.get("forks_count", 0),
                "updated_at": r.get("updated_at", ""),
                "html_url": r.get("html_url", ""),
            }
            for r in data.get("items", [])
        ],
    }
    return json.dumps(results, indent=2, ensure_ascii=False)


@mcp.tool()
async def search_code(
    query: Annotated[str, Field(description="Search query (e.g. 'def main repo:owner/repo', 'import fastapi language:python')")],

    per_page: Annotated[int, Field(description="Results per page (max 100)")] = 20,
    page: Annotated[int, Field(description="Page number")] = 1,) -> str:
    """Search code across GitHub repositories.
    """
    params = {"q": query, "per_page": clamp_per_page(per_page), "page": clamp_page(page)}
    data = await github.get("/search/code", params=params)
    results = {
        "total_count": data.get("total_count", 0),
        "items": [
            {
                "name": r.get("name", ""),
                "path": r.get("path", ""),
                "repository": r.get("repository", {}).get("full_name", ""),
                "html_url": r.get("html_url", ""),
            }
            for r in data.get("items", [])
        ],
    }
    return json.dumps(results, indent=2, ensure_ascii=False)


@mcp.tool()
async def search_issues(
    query: Annotated[str, Field(description="Search query (e.g. 'bug repo:owner/repo', 'is:open is:issue label:bug')")],

    sort: Annotated[str, Field(description="Sort by (best-match, comments, reactions, created, updated)")] = "best-match",
    order: Annotated[str, Field(description="Sort order (asc, desc)")] = "desc",
    per_page: Annotated[int, Field(description="Results per page (max 100)")] = 20,
    page: Annotated[int, Field(description="Page number")] = 1,) -> str:
    """Search issues and pull requests across GitHub.
    """
    validate_enum(order, VALID_DIRECTIONS, "order")
    params: dict = {"q": query, "per_page": clamp_per_page(per_page), "page": clamp_page(page)}
    if sort != "best-match":
        params["sort"] = sort
    params["order"] = order
    data = await github.get("/search/issues", params=params)
    results = {
        "total_count": data.get("total_count", 0),
        "items": [
            {
                "number": r["number"],
                "title": r["title"],
                "state": r["state"],
                "author": r.get("user", {}).get("login", ""),
                "repository_url": r.get("repository_url", "").replace("https://api.github.com/repos/", ""),
                "is_pull_request": "pull_request" in r,
                "created_at": r.get("created_at", ""),
                "html_url": r.get("html_url", ""),
            }
            for r in data.get("items", [])
        ],
    }
    return json.dumps(results, indent=2, ensure_ascii=False)


@mcp.tool()
async def search_users(
    query: Annotated[str, Field(description="Search query (e.g. 'tom language:python', 'location:korea followers:>100')")],

    sort: Annotated[str, Field(description="Sort by (best-match, followers, repositories, joined)")] = "best-match",
    order: Annotated[str, Field(description="Sort order (asc, desc)")] = "desc",
    per_page: Annotated[int, Field(description="Results per page (max 100)")] = 20,
    page: Annotated[int, Field(description="Page number")] = 1,) -> str:
    """Search GitHub users.
    """
    validate_enum(order, VALID_DIRECTIONS, "order")
    params: dict = {"q": query, "per_page": clamp_per_page(per_page), "page": clamp_page(page)}
    if sort != "best-match":
        params["sort"] = sort
    params["order"] = order
    data = await github.get("/search/users", params=params)
    results = {
        "total_count": data.get("total_count", 0),
        "items": [
            {
                "login": u.get("login", ""),
                "type": u.get("type", ""),
                "html_url": u.get("html_url", ""),
                "avatar_url": u.get("avatar_url", ""),
            }
            for u in data.get("items", [])
        ],
    }
    return json.dumps(results, indent=2, ensure_ascii=False)
