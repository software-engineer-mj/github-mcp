"""GitHub Actions tools: list workflows/runs, trigger workflows, cancel runs."""

import json

from github_mcp import mcp
from github_mcp.client import github
from github_mcp.validators import clamp_page, clamp_per_page
from typing import Annotated

from pydantic import Field


@mcp.tool()
async def list_workflows(
    owner: Annotated[str, Field(description="Repository owner")],

    repo: Annotated[str, Field(description="Repository name")],

    per_page: Annotated[int, Field(description="Results per page (max 100)")] = 30,
    page: Annotated[int, Field(description="Page number")] = 1,) -> str:
    """List GitHub Actions workflows in a repository.
    """
    params = {"per_page": clamp_per_page(per_page), "page": clamp_page(page)}
    data = await github.get(f"/repos/{owner}/{repo}/actions/workflows", params=params)
    workflows = [
        {
            "id": w["id"],
            "name": w["name"],
            "path": w["path"],
            "state": w["state"],
            "html_url": w.get("html_url", ""),
        }
        for w in data.get("workflows", [])
    ]
    return json.dumps(
        {"total_count": data.get("total_count", 0), "workflows": workflows},
        indent=2,
        ensure_ascii=False,
    )


@mcp.tool()
async def list_workflow_runs(
    owner: Annotated[str, Field(description="Repository owner")],

    repo: Annotated[str, Field(description="Repository name")],

    workflow_id: Annotated[str | None, Field(description="Workflow ID or filename (e.g. 'ci.yml') to filter by")] = None,
    branch: Annotated[str | None, Field(description="Filter by branch name")] = None,
    status: Annotated[str | None, Field(description="Filter by status (completed, action_required, cancelled, failure, neutral, skipped, stale, success, timed_out, in_progress, queued, requested, waiting, pending)")] = None,
    per_page: Annotated[int, Field(description="Results per page (max 100)")] = 20,
    page: Annotated[int, Field(description="Page number")] = 1,) -> str:
    """List workflow runs for a repository or specific workflow.
    """
    params: dict = {"per_page": clamp_per_page(per_page), "page": clamp_page(page)}
    if branch:
        params["branch"] = branch
    if status:
        params["status"] = status

    if workflow_id:
        path = f"/repos/{owner}/{repo}/actions/workflows/{workflow_id}/runs"
    else:
        path = f"/repos/{owner}/{repo}/actions/runs"

    data = await github.get(path, params=params)
    runs = [
        {
            "id": r["id"],
            "name": r.get("name", ""),
            "status": r["status"],
            "conclusion": r.get("conclusion"),
            "branch": r.get("head_branch", ""),
            "event": r.get("event", ""),
            "created_at": r.get("created_at", ""),
            "updated_at": r.get("updated_at", ""),
            "html_url": r.get("html_url", ""),
        }
        for r in data.get("workflow_runs", [])
    ]
    return json.dumps(
        {"total_count": data.get("total_count", 0), "runs": runs},
        indent=2,
        ensure_ascii=False,
    )


@mcp.tool()
async def trigger_workflow(
    owner: Annotated[str, Field(description="Repository owner")],

    repo: Annotated[str, Field(description="Repository name")],

    workflow_id: Annotated[str, Field(description="Workflow ID or filename (e.g. 'deploy.yml')")],

    ref: Annotated[str, Field(description="Branch or tag to run the workflow on")],

    inputs: Annotated[dict | None, Field(description="Workflow input parameters as key-value pairs")] = None,) -> str:
    """Trigger a workflow dispatch event to run a workflow.
    """
    payload: dict = {"ref": ref}
    if inputs:
        payload["inputs"] = inputs
    await github.post(
        f"/repos/{owner}/{repo}/actions/workflows/{workflow_id}/dispatches",
        json=payload,
    )
    return json.dumps(
        {"status": "success", "message": f"Workflow {workflow_id} triggered on {ref}"},
        indent=2,
        ensure_ascii=False,
    )


@mcp.tool()
async def cancel_workflow_run(
    owner: Annotated[str, Field(description="Repository owner")],

    repo: Annotated[str, Field(description="Repository name")],

    run_id: Annotated[int, Field(description="Workflow run ID")],
) -> str:
    """Cancel a workflow run.
    """
    await github.post(f"/repos/{owner}/{repo}/actions/runs/{run_id}/cancel")
    return json.dumps(
        {"status": "success", "message": f"Workflow run {run_id} cancelled"},
        indent=2,
        ensure_ascii=False,
    )
