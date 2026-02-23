"""Organization tools: list user orgs, get org details, list members."""

import json

from github_mcp import mcp
from github_mcp.client import github
from github_mcp.validators import VALID_ORG_ROLES, clamp_page, clamp_per_page, validate_enum
from typing import Annotated

from pydantic import Field


@mcp.tool()
async def list_user_orgs(
    per_page: Annotated[int, Field(description="Results per page (max 100)")] = 30,
    page: Annotated[int, Field(description="Page number")] = 1,
) -> str:
    """List organizations for the authenticated user.
    """
    params = {"per_page": clamp_per_page(per_page), "page": clamp_page(page)}
    data = await github.get("/user/orgs", params=params)
    orgs = [
        {
            "login": o.get("login", ""),
            "description": o.get("description", ""),
            "avatar_url": o.get("avatar_url", ""),
        }
        for o in data
    ]
    return json.dumps(orgs, indent=2, ensure_ascii=False)


@mcp.tool()
async def get_organization(
    org: Annotated[str, Field(description="Organization name")],
) -> str:
    """Get detailed information about an organization.
    """
    data = await github.get(f"/orgs/{org}")
    info = {
        "login": data.get("login", ""),
        "name": data.get("name", ""),
        "description": data.get("description", ""),
        "blog": data.get("blog", ""),
        "location": data.get("location", ""),
        "email": data.get("email", ""),
        "public_repos": data.get("public_repos", 0),
        "followers": data.get("followers", 0),
        "created_at": data.get("created_at", ""),
        "html_url": data.get("html_url", ""),
        "avatar_url": data.get("avatar_url", ""),
    }
    return json.dumps(info, indent=2, ensure_ascii=False)


@mcp.tool()
async def list_org_members(
    org: Annotated[str, Field(description="Organization name")],

    role: Annotated[str, Field(description="Filter by role (all, admin, member)")] = "all",
    per_page: Annotated[int, Field(description="Results per page (max 100)")] = 30,
    page: Annotated[int, Field(description="Page number")] = 1,) -> str:
    """List members of an organization.
    """
    validate_enum(role, VALID_ORG_ROLES, "role")
    params = {"role": role, "per_page": clamp_per_page(per_page), "page": clamp_page(page)}
    data = await github.get(f"/orgs/{org}/members", params=params)
    members = [
        {
            "login": m.get("login", ""),
            "type": m.get("type", ""),
            "html_url": m.get("html_url", ""),
            "avatar_url": m.get("avatar_url", ""),
        }
        for m in data
    ]
    return json.dumps(members, indent=2, ensure_ascii=False)
