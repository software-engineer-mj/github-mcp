"""File tools: create, update, and delete files via the GitHub Contents API."""

import base64
import json

from github_mcp import mcp
from github_mcp.client import github
from typing import Annotated

from pydantic import Field


@mcp.tool()
async def create_or_update_file(
    owner: Annotated[str, Field(description="Repository owner")],

    repo: Annotated[str, Field(description="Repository name")],

    path: Annotated[str, Field(description="File path in the repository")],

    content: Annotated[str, Field(description="File content (plain text, will be base64 encoded automatically)")],

    message: Annotated[str, Field(description="Commit message")],

    branch: Annotated[str | None, Field(description="Branch name (defaults to default branch)")] = None,
    sha: Annotated[str | None, Field(description="Current blob SHA of the file (required for updates, omit for new files)")] = None,) -> str:
    """Create or update a file in a repository. To update, you must provide the current file's SHA.
    """
    encoded = base64.b64encode(content.encode("utf-8")).decode("ascii")
    payload: dict = {
        "message": message,
        "content": encoded,
    }
    if branch:
        payload["branch"] = branch
    if sha:
        payload["sha"] = sha

    data = await github.put(f"/repos/{owner}/{repo}/contents/{path}", json=payload)
    return json.dumps(
        {
            "path": data["content"]["path"],
            "sha": data["content"]["sha"],
            "html_url": data["content"]["html_url"],
            "commit_sha": data["commit"]["sha"][:7],
            "commit_message": data["commit"]["message"],
        },
        indent=2,
        ensure_ascii=False,
    )


@mcp.tool()
async def delete_file(
    owner: Annotated[str, Field(description="Repository owner")],

    repo: Annotated[str, Field(description="Repository name")],

    path: Annotated[str, Field(description="File path to delete")],

    message: Annotated[str, Field(description="Commit message")],

    sha: Annotated[str, Field(description="Current blob SHA of the file (get it from get_file_contents)")],

    branch: Annotated[str | None, Field(description="Branch name (defaults to default branch)")] = None,) -> str:
    """Delete a file from a repository.
    """
    payload: dict = {
        "message": message,
        "sha": sha,
    }
    if branch:
        payload["branch"] = branch

    data = await github.delete_with_body(f"/repos/{owner}/{repo}/contents/{path}", json=payload)
    return json.dumps(
        {
            "path": path,
            "status": "deleted",
            "commit_sha": data["commit"]["sha"][:7],
        },
        indent=2,
        ensure_ascii=False,
    )
