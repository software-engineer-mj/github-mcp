"""Tag tools: list tags and get annotated tag details."""

import json

from github_mcp import mcp
from github_mcp.client import github
from github_mcp.validators import clamp_page, clamp_per_page
from typing import Annotated

from pydantic import Field


@mcp.tool()
async def list_tags(
    owner: Annotated[str, Field(description="Repository owner")],

    repo: Annotated[str, Field(description="Repository name")],

    per_page: Annotated[int, Field(description="Results per page (max 100)")] = 30,
    page: Annotated[int, Field(description="Page number")] = 1,) -> str:
    """List tags in a repository.
    """
    params = {"per_page": clamp_per_page(per_page), "page": clamp_page(page)}
    data = await github.get(f"/repos/{owner}/{repo}/tags", params=params)
    tags = [
        {
            "name": t.get("name", ""),
            "sha": t.get("commit", {}).get("sha", "")[:7],
            "tarball_url": t.get("tarball_url", ""),
            "zipball_url": t.get("zipball_url", ""),
        }
        for t in data
    ]
    return json.dumps(tags, indent=2, ensure_ascii=False)


@mcp.tool()
async def get_tag(
    owner: Annotated[str, Field(description="Repository owner")],
    repo: Annotated[str, Field(description="Repository name")],
    tag_sha: Annotated[str, Field(description="Tag object SHA")],
) -> str:
    """Get an annotated tag object by its SHA. Only works for annotated tags, not lightweight tags.
    """
    data = await github.get(f"/repos/{owner}/{repo}/git/tags/{tag_sha}")
    info = {
        "tag": data.get("tag", ""),
        "sha": data.get("sha", ""),
        "message": data.get("message", ""),
        "tagger": {
            "name": data.get("tagger", {}).get("name", ""),
            "email": data.get("tagger", {}).get("email", ""),
            "date": data.get("tagger", {}).get("date", ""),
        },
        "object": {
            "type": data.get("object", {}).get("type", ""),
            "sha": data.get("object", {}).get("sha", ""),
        },
    }
    return json.dumps(info, indent=2, ensure_ascii=False)
