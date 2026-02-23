"""Commit status and check run tools: query CI/CD results and set commit statuses."""

import json

from github_mcp import mcp
from github_mcp.client import github
from github_mcp.validators import VALID_CHECK_STATUS_FILTERS, VALID_STATUS_STATES, clamp_page, clamp_per_page, validate_enum
from typing import Annotated

from pydantic import Field


@mcp.tool()
async def list_commit_statuses(
    owner: Annotated[str, Field(description="Repository owner")],

    repo: Annotated[str, Field(description="Repository name")],

    ref: Annotated[str, Field(description="Git reference (branch name, tag, or commit SHA)")],

    per_page: Annotated[int, Field(description="Results per page (max 100)")] = 30,
    page: Annotated[int, Field(description="Page number")] = 1,) -> str:
    """List commit statuses for a reference (branch, tag, or SHA).
    """
    params = {"per_page": clamp_per_page(per_page), "page": clamp_page(page)}
    data = await github.get(f"/repos/{owner}/{repo}/commits/{ref}/statuses", params=params)
    statuses = [
        {
            "id": s["id"],
            "state": s["state"],
            "context": s.get("context", ""),
            "description": s.get("description", ""),
            "target_url": s.get("target_url", ""),
            "creator": s.get("creator", {}).get("login", ""),
            "created_at": s.get("created_at", ""),
            "updated_at": s.get("updated_at", ""),
        }
        for s in data
    ]
    return json.dumps(statuses, indent=2, ensure_ascii=False)


@mcp.tool()
async def create_commit_status(
    owner: Annotated[str, Field(description="Repository owner")],

    repo: Annotated[str, Field(description="Repository name")],

    sha: Annotated[str, Field(description="Commit SHA to set status on")],

    state: Annotated[str, Field(description="Status state (error, failure, pending, success)")],

    context: Annotated[str, Field(description="Label to differentiate this status (e.g. 'ci/tests')")] = "default",
    description: Annotated[str | None, Field(description="Short description of the status")] = None,
    target_url: Annotated[str | None, Field(description="URL to link to for more details (e.g. CI build page)")] = None,) -> str:
    """Create a commit status for a specific SHA.
    """
    validate_enum(state, VALID_STATUS_STATES, "state")
    payload: dict = {"state": state, "context": context}
    if description is not None:
        payload["description"] = description
    if target_url is not None:
        payload["target_url"] = target_url

    data = await github.post(f"/repos/{owner}/{repo}/statuses/{sha}", json=payload)
    return json.dumps(
        {
            "id": data["id"],
            "state": data["state"],
            "context": data.get("context", ""),
            "description": data.get("description", ""),
            "target_url": data.get("target_url", ""),
            "creator": data.get("creator", {}).get("login", ""),
            "created_at": data.get("created_at", ""),
        },
        indent=2,
        ensure_ascii=False,
    )


@mcp.tool()
async def list_check_runs(
    owner: Annotated[str, Field(description="Repository owner")],

    repo: Annotated[str, Field(description="Repository name")],

    ref: Annotated[str, Field(description="Git reference (branch name, tag, or commit SHA)")],

    check_name: Annotated[str | None, Field(description="Filter by check name")] = None,
    status: Annotated[str | None, Field(description="Filter by status (queued, in_progress, completed)")] = None,
    per_page: Annotated[int, Field(description="Results per page (max 100)")] = 30,
    page: Annotated[int, Field(description="Page number")] = 1,) -> str:
    """List check runs for a reference (branch, tag, or SHA).
    """
    params: dict = {"per_page": clamp_per_page(per_page), "page": clamp_page(page)}
    if check_name:
        params["check_name"] = check_name
    if status:
        validate_enum(status, VALID_CHECK_STATUS_FILTERS, "status")
        params["status"] = status

    data = await github.get(f"/repos/{owner}/{repo}/commits/{ref}/check-runs", params=params)
    check_runs = [
        {
            "id": cr["id"],
            "name": cr["name"],
            "status": cr["status"],
            "conclusion": cr.get("conclusion"),
            "started_at": cr.get("started_at", ""),
            "completed_at": cr.get("completed_at", ""),
            "html_url": cr.get("html_url", ""),
            "app": cr.get("app", {}).get("name", ""),
            "output_title": cr.get("output", {}).get("title", ""),
            "output_summary": cr.get("output", {}).get("summary", ""),
        }
        for cr in data.get("check_runs", [])
    ]
    return json.dumps(
        {"total_count": data.get("total_count", 0), "check_runs": check_runs},
        indent=2,
        ensure_ascii=False,
    )


@mcp.tool()
async def get_check_run(
    owner: Annotated[str, Field(description="Repository owner")],

    repo: Annotated[str, Field(description="Repository name")],

    check_run_id: Annotated[int, Field(description="Check run ID")],
) -> str:
    """Get a single check run by ID.
    """
    data = await github.get(f"/repos/{owner}/{repo}/check-runs/{check_run_id}")
    return json.dumps(
        {
            "id": data["id"],
            "name": data["name"],
            "status": data["status"],
            "conclusion": data.get("conclusion"),
            "started_at": data.get("started_at", ""),
            "completed_at": data.get("completed_at", ""),
            "html_url": data.get("html_url", ""),
            "app": data.get("app", {}).get("name", ""),
            "output": {
                "title": data.get("output", {}).get("title", ""),
                "summary": data.get("output", {}).get("summary", ""),
                "text": data.get("output", {}).get("text", ""),
                "annotations_count": data.get("output", {}).get("annotations_count", 0),
            },
        },
        indent=2,
        ensure_ascii=False,
    )
