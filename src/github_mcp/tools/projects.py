"""Project tools: list repository and organization projects (classic)."""

import json

from github_mcp import mcp
from github_mcp.client import github
from github_mcp.validators import VALID_STATES, clamp_page, clamp_per_page, validate_enum
from typing import Annotated

from pydantic import Field


@mcp.tool()
async def list_repo_projects(
    owner: Annotated[str, Field(description="Repository owner")],

    repo: Annotated[str, Field(description="Repository name")],

    state: Annotated[str, Field(description="Project state (open, closed, all)")] = "open",
    per_page: Annotated[int, Field(description="Results per page (max 100)")] = 30,
    page: Annotated[int, Field(description="Page number")] = 1,) -> str:
    """List projects in a repository (classic projects).
    """
    validate_enum(state, VALID_STATES, "state")
    params = {"state": state, "per_page": clamp_per_page(per_page), "page": clamp_page(page)}
    data = await github.get(f"/repos/{owner}/{repo}/projects", params=params)
    projects = [
        {
            "id": p["id"],
            "name": p.get("name", ""),
            "body": p.get("body", ""),
            "state": p.get("state", ""),
            "number": p.get("number", 0),
            "created_at": p.get("created_at", ""),
            "updated_at": p.get("updated_at", ""),
            "html_url": p.get("html_url", ""),
        }
        for p in data
    ]
    return json.dumps(projects, indent=2, ensure_ascii=False)


@mcp.tool()
async def list_org_projects(
    org: Annotated[str, Field(description="Organization name")],

    state: Annotated[str, Field(description="Project state (open, closed, all)")] = "open",
    per_page: Annotated[int, Field(description="Results per page (max 100)")] = 30,
    page: Annotated[int, Field(description="Page number")] = 1,) -> str:
    """List projects in an organization (classic projects).
    """
    validate_enum(state, VALID_STATES, "state")
    params = {"state": state, "per_page": clamp_per_page(per_page), "page": clamp_page(page)}
    data = await github.get(f"/orgs/{org}/projects", params=params)
    projects = [
        {
            "id": p["id"],
            "name": p.get("name", ""),
            "body": p.get("body", ""),
            "state": p.get("state", ""),
            "number": p.get("number", 0),
            "created_at": p.get("created_at", ""),
            "updated_at": p.get("updated_at", ""),
            "html_url": p.get("html_url", ""),
        }
        for p in data
    ]
    return json.dumps(projects, indent=2, ensure_ascii=False)
