"""User tools: get authenticated user profile and public user profiles."""

import json
from typing import Annotated

from pydantic import Field

from github_mcp import mcp
from github_mcp.client import github


@mcp.tool()
async def get_authenticated_user() -> str:
    """Get information about the currently authenticated user."""
    data = await github.get("/user")
    info = {
        "login": data.get("login", ""),
        "name": data.get("name", ""),
        "email": data.get("email", ""),
        "bio": data.get("bio", ""),
        "company": data.get("company", ""),
        "location": data.get("location", ""),
        "public_repos": data.get("public_repos", 0),
        "followers": data.get("followers", 0),
        "following": data.get("following", 0),
        "created_at": data.get("created_at", ""),
        "html_url": data.get("html_url", ""),
        "avatar_url": data.get("avatar_url", ""),
    }
    return json.dumps(info, indent=2, ensure_ascii=False)


@mcp.tool()
async def get_user(
    username: Annotated[str, Field(description="GitHub username")],
) -> str:
    """Get public information about a GitHub user."""
    data = await github.get(f"/users/{username}")
    info = {
        "login": data.get("login", ""),
        "name": data.get("name", ""),
        "bio": data.get("bio", ""),
        "company": data.get("company", ""),
        "location": data.get("location", ""),
        "public_repos": data.get("public_repos", 0),
        "followers": data.get("followers", 0),
        "following": data.get("following", 0),
        "created_at": data.get("created_at", ""),
        "html_url": data.get("html_url", ""),
        "avatar_url": data.get("avatar_url", ""),
    }
    return json.dumps(info, indent=2, ensure_ascii=False)
