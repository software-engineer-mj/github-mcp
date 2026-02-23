"""Release tools: list releases, get latest, create new releases."""

import json

from github_mcp import mcp
from github_mcp.client import github
from github_mcp.validators import clamp_page, clamp_per_page
from typing import Annotated

from pydantic import Field


@mcp.tool()
async def list_releases(
    owner: Annotated[str, Field(description="Repository owner")],

    repo: Annotated[str, Field(description="Repository name")],

    per_page: Annotated[int, Field(description="Results per page (max 100)")] = 20,
    page: Annotated[int, Field(description="Page number")] = 1,) -> str:
    """List releases in a repository.
    """
    params = {"per_page": clamp_per_page(per_page), "page": clamp_page(page)}
    data = await github.get(f"/repos/{owner}/{repo}/releases", params=params)
    releases = [
        {
            "id": r["id"],
            "tag_name": r.get("tag_name", ""),
            "name": r.get("name", ""),
            "draft": r.get("draft", False),
            "prerelease": r.get("prerelease", False),
            "author": r.get("author", {}).get("login", ""),
            "created_at": r.get("created_at", ""),
            "published_at": r.get("published_at"),
            "html_url": r.get("html_url", ""),
            "assets_count": len(r.get("assets", [])),
        }
        for r in data
    ]
    return json.dumps(releases, indent=2, ensure_ascii=False)


@mcp.tool()
async def get_latest_release(
    owner: Annotated[str, Field(description="Repository owner")],
    repo: Annotated[str, Field(description="Repository name")],
) -> str:
    """Get the latest published release of a repository.
    """
    data = await github.get(f"/repos/{owner}/{repo}/releases/latest")
    info = {
        "id": data["id"],
        "tag_name": data.get("tag_name", ""),
        "name": data.get("name", ""),
        "body": data.get("body", ""),
        "draft": data.get("draft", False),
        "prerelease": data.get("prerelease", False),
        "author": data.get("author", {}).get("login", ""),
        "created_at": data.get("created_at", ""),
        "published_at": data.get("published_at"),
        "html_url": data.get("html_url", ""),
        "assets": [
            {
                "name": a.get("name", ""),
                "size": a.get("size", 0),
                "download_count": a.get("download_count", 0),
                "browser_download_url": a.get("browser_download_url", ""),
            }
            for a in data.get("assets", [])
        ],
    }
    return json.dumps(info, indent=2, ensure_ascii=False)


@mcp.tool()
async def create_release(
    owner: Annotated[str, Field(description="Repository owner")],

    repo: Annotated[str, Field(description="Repository name")],

    tag_name: Annotated[str, Field(description="Tag name for the release (e.g. 'v1.0.0')")],

    name: Annotated[str | None, Field(description="Release name/title")] = None,
    body: Annotated[str | None, Field(description="Release description (markdown supported)")] = None,
    target_commitish: Annotated[str | None, Field(description="Branch or commit SHA to tag (defaults to default branch)")] = None,
    draft: Annotated[bool, Field(description="Create as draft")] = False,
    prerelease: Annotated[bool, Field(description="Mark as prerelease")] = False,
    generate_release_notes: Annotated[bool, Field(description="Auto-generate release notes from commits")] = False,) -> str:
    """Create a new release.
    """
    payload: dict = {
        "tag_name": tag_name,
        "draft": draft,
        "prerelease": prerelease,
        "generate_release_notes": generate_release_notes,
    }
    if name:
        payload["name"] = name
    if body:
        payload["body"] = body
    if target_commitish:
        payload["target_commitish"] = target_commitish
    data = await github.post(f"/repos/{owner}/{repo}/releases", json=payload)
    return json.dumps(
        {
            "id": data["id"],
            "tag_name": data.get("tag_name", ""),
            "name": data.get("name", ""),
            "html_url": data.get("html_url", ""),
            "draft": data.get("draft", False),
        },
        indent=2,
        ensure_ascii=False,
    )


@mcp.tool()
async def get_release_by_tag(
    owner: Annotated[str, Field(description="Repository owner")],
    repo: Annotated[str, Field(description="Repository name")],
    tag: Annotated[str, Field(description="Tag name")],
) -> str:
    """Get a release by its tag name.
    """
    data = await github.get(f"/repos/{owner}/{repo}/releases/tags/{tag}")
    info = {
        "id": data["id"],
        "tag_name": data.get("tag_name", ""),
        "name": data.get("name", ""),
        "body": data.get("body", ""),
        "draft": data.get("draft", False),
        "prerelease": data.get("prerelease", False),
        "author": data.get("author", {}).get("login", ""),
        "created_at": data.get("created_at", ""),
        "published_at": data.get("published_at"),
        "html_url": data.get("html_url", ""),
        "assets": [
            {
                "name": a.get("name", ""),
                "size": a.get("size", 0),
                "download_count": a.get("download_count", 0),
                "browser_download_url": a.get("browser_download_url", ""),
            }
            for a in data.get("assets", [])
        ],
    }
    return json.dumps(info, indent=2, ensure_ascii=False)
