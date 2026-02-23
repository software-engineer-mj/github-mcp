"""Gist tools: list, get, and create GitHub gists."""

import json

from github_mcp import mcp
from github_mcp.client import github
from github_mcp.validators import clamp_page, clamp_per_page
from typing import Annotated

from pydantic import Field


@mcp.tool()
async def list_gists(
    username: Annotated[str | None, Field(description="GitHub username (omit for authenticated user's gists)")] = None,
    per_page: Annotated[int, Field(description="Results per page (max 100)")] = 20,
    page: Annotated[int, Field(description="Page number")] = 1,) -> str:
    """List gists for a user or the authenticated user.
    """
    params = {"per_page": clamp_per_page(per_page), "page": clamp_page(page)}
    path = f"/users/{username}/gists" if username else "/gists"
    data = await github.get(path, params=params)
    gists = [
        {
            "id": g["id"],
            "description": g.get("description", ""),
            "public": g.get("public", False),
            "files": list(g.get("files", {}).keys()),
            "comments": g.get("comments", 0),
            "created_at": g.get("created_at", ""),
            "updated_at": g.get("updated_at", ""),
            "html_url": g.get("html_url", ""),
        }
        for g in data
    ]
    return json.dumps(gists, indent=2, ensure_ascii=False)


@mcp.tool()
async def get_gist(
    gist_id: Annotated[str, Field(description="Gist ID")],
) -> str:
    """Get a specific gist with its file contents.
    """
    data = await github.get(f"/gists/{gist_id}")
    files = {}
    for name, f in data.get("files", {}).items():
        files[name] = {
            "filename": f.get("filename", ""),
            "language": f.get("language", ""),
            "size": f.get("size", 0),
            "content": f.get("content", ""),
        }
    info = {
        "id": data["id"],
        "description": data.get("description", ""),
        "public": data.get("public", False),
        "owner": data.get("owner", {}).get("login") if data.get("owner") else None,
        "files": files,
        "comments": data.get("comments", 0),
        "created_at": data.get("created_at", ""),
        "updated_at": data.get("updated_at", ""),
        "html_url": data.get("html_url", ""),
    }
    return json.dumps(info, indent=2, ensure_ascii=False)


@mcp.tool()
async def create_gist(
    files: Annotated[dict[str, str], Field(description="Dictionary of filename to file content (e.g. {\"hello.py\": \"print('hello')\"})")],

    description: Annotated[str, Field(description="Gist description")] = "",
    public: Annotated[bool, Field(description="Whether the gist is public")] = False,) -> str:
    """Create a new gist.
    """
    gist_files = {name: {"content": content} for name, content in files.items()}
    payload = {
        "description": description,
        "public": public,
        "files": gist_files,
    }
    data = await github.post("/gists", json=payload)
    return json.dumps(
        {
            "id": data["id"],
            "html_url": data["html_url"],
            "files": list(data.get("files", {}).keys()),
            "public": data.get("public", False),
        },
        indent=2,
        ensure_ascii=False,
    )


@mcp.tool()
async def update_gist(
    gist_id: Annotated[str, Field(description="Gist ID")],

    description: Annotated[str | None, Field(description="New description (omit to keep current)")] = None,
    files: Annotated[dict[str, str] | None, Field(description="Dictionary of filename to new content. Empty string deletes the file.")] = None,) -> str:
    """Update an existing gist. Provide files to add/update, or set a filename's content to empty string to delete it.
    """
    payload: dict = {}
    if description is not None:
        payload["description"] = description
    if files is not None:
        gist_files: dict = {}
        for name, content in files.items():
            if content == "":
                gist_files[name] = None
            else:
                gist_files[name] = {"content": content}
        payload["files"] = gist_files
    data = await github.patch(f"/gists/{gist_id}", json=payload)
    return json.dumps(
        {
            "id": data["id"],
            "html_url": data.get("html_url", ""),
            "description": data.get("description", ""),
            "files": list(data.get("files", {}).keys()),
            "updated_at": data.get("updated_at", ""),
        },
        indent=2,
        ensure_ascii=False,
    )
