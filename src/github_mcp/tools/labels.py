"""Label tools: list, create, and delete repository labels."""

import json

from github_mcp import mcp
from github_mcp.client import github
from github_mcp.validators import clamp_page, clamp_per_page
from typing import Annotated

from pydantic import Field


@mcp.tool()
async def list_labels(
    owner: Annotated[str, Field(description="Repository owner")],

    repo: Annotated[str, Field(description="Repository name")],

    per_page: Annotated[int, Field(description="Results per page (max 100)")] = 30,
    page: Annotated[int, Field(description="Page number")] = 1,) -> str:
    """List labels in a repository.
    """
    params = {"per_page": clamp_per_page(per_page), "page": clamp_page(page)}
    data = await github.get(f"/repos/{owner}/{repo}/labels", params=params)
    labels = [
        {
            "name": la.get("name", ""),
            "color": la.get("color", ""),
            "description": la.get("description", ""),
        }
        for la in data
    ]
    return json.dumps(labels, indent=2, ensure_ascii=False)


@mcp.tool()
async def create_label(
    owner: Annotated[str, Field(description="Repository owner")],

    repo: Annotated[str, Field(description="Repository name")],

    name: Annotated[str, Field(description="Label name")],

    color: Annotated[str, Field(description="Label color hex code without # (e.g. 'ff0000' for red)")],

    description: Annotated[str, Field(description="Label description")] = "",) -> str:
    """Create a label in a repository.
    """
    payload = {"name": name, "color": color, "description": description}
    data = await github.post(f"/repos/{owner}/{repo}/labels", json=payload)
    return json.dumps(
        {
            "name": data["name"],
            "color": data["color"],
            "description": data.get("description", ""),
        },
        indent=2,
        ensure_ascii=False,
    )


@mcp.tool()
async def delete_label(
    owner: Annotated[str, Field(description="Repository owner")],
    repo: Annotated[str, Field(description="Repository name")],
    name: Annotated[str, Field(description="Label name to delete")],
) -> str:
    """Delete a label from a repository.
    """
    await github.delete(f"/repos/{owner}/{repo}/labels/{name}")
    return json.dumps({"name": name, "status": "deleted"}, indent=2, ensure_ascii=False)
