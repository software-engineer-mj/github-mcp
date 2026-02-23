"""Git Data API tools: tree operations and programmatic file pushing."""

import base64
import json

from github_mcp import mcp
from github_mcp.client import github
from typing import Annotated

from pydantic import Field


@mcp.tool()
async def get_repository_tree(
    owner: Annotated[str, Field(description="Repository owner")],

    repo: Annotated[str, Field(description="Repository name")],

    tree_sha: Annotated[str, Field(description="SHA of the tree, commit, or branch name (e.g. 'main')")],

    recursive: Annotated[bool, Field(description="Recursively get all nested trees")] = False,) -> str:
    """Get a repository tree (directory listing) by SHA or branch name.
    Set recursive=True to get the full nested file tree.
    """
    params: dict = {}
    if recursive:
        params["recursive"] = "1"
    data = await github.get(f"/repos/{owner}/{repo}/git/trees/{tree_sha}", params=params)
    info = {
        "sha": data.get("sha", ""),
        "truncated": data.get("truncated", False),
        "tree": [
            {
                "path": item.get("path", ""),
                "mode": item.get("mode", ""),
                "type": item.get("type", ""),
                "sha": item.get("sha", ""),
                "size": item.get("size"),
            }
            for item in data.get("tree", [])
        ],
    }
    return json.dumps(info, indent=2, ensure_ascii=False)


@mcp.tool()
async def push_files(
    owner: Annotated[str, Field(description="Repository owner")],

    repo: Annotated[str, Field(description="Repository name")],

    branch: Annotated[str, Field(description="Target branch name")],

    files: Annotated[dict[str, str], Field(description="Dictionary of file paths to file contents (e.g. {\"src/main.py\": \"print('hello')\"})")],

    message: Annotated[str, Field(description="Commit message")],
) -> str:
    """Push multiple files to a branch in a single commit using the Git Data API.
    This creates blobs, a tree, a commit, and updates the branch ref atomically.
    """
    # Step 1: Get current branch HEAD
    ref_data = await github.get(f"/repos/{owner}/{repo}/git/ref/heads/{branch}")
    head_sha = ref_data["object"]["sha"]

    # Step 2: Get the current commit to find the base tree
    commit_data = await github.get(f"/repos/{owner}/{repo}/git/commits/{head_sha}")
    base_tree_sha = commit_data["tree"]["sha"]

    # Step 3: Create blobs for each file
    tree_items = []
    for path, content in files.items():
        encoded = base64.b64encode(content.encode("utf-8")).decode("ascii")
        blob = await github.post(
            f"/repos/{owner}/{repo}/git/blobs",
            json={"content": encoded, "encoding": "base64"},
        )
        tree_items.append(
            {
                "path": path,
                "mode": "100644",
                "type": "blob",
                "sha": blob["sha"],
            }
        )

    # Step 4: Create new tree with base_tree
    tree_data = await github.post(
        f"/repos/{owner}/{repo}/git/trees",
        json={"base_tree": base_tree_sha, "tree": tree_items},
    )

    # Step 5: Create commit
    new_commit = await github.post(
        f"/repos/{owner}/{repo}/git/commits",
        json={
            "message": message,
            "tree": tree_data["sha"],
            "parents": [head_sha],
        },
    )

    # Step 6: Update branch ref
    await github.patch(
        f"/repos/{owner}/{repo}/git/refs/heads/{branch}",
        json={"sha": new_commit["sha"]},
    )

    return json.dumps(
        {
            "commit_sha": new_commit["sha"][:7],
            "tree_sha": tree_data["sha"][:7],
            "message": message,
            "branch": branch,
            "files_pushed": list(files.keys()),
        },
        indent=2,
        ensure_ascii=False,
    )
