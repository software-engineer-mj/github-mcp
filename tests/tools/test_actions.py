"""Tests for GitHub Actions tools."""

import json
from unittest.mock import AsyncMock, patch

from github_mcp.tools.actions import (
    cancel_workflow_run,
    list_workflow_runs,
    list_workflows,
    trigger_workflow,
)


@patch("github_mcp.tools.actions.github")
class TestListWorkflows:
    async def test_returns_workflows(self, mock_github):
        mock_github.get = AsyncMock(
            return_value={
                "total_count": 1,
                "workflows": [
                    {
                        "id": 1,
                        "name": "CI",
                        "path": ".github/workflows/ci.yml",
                        "state": "active",
                        "html_url": "https://github.com/octocat/Hello-World/actions/workflows/ci.yml",
                    }
                ],
            }
        )
        result = json.loads(await list_workflows("octocat", "Hello-World"))
        assert result["total_count"] == 1
        assert result["workflows"][0]["name"] == "CI"


@patch("github_mcp.tools.actions.github")
class TestListWorkflowRuns:
    async def test_returns_runs(self, mock_github):
        mock_github.get = AsyncMock(
            return_value={
                "total_count": 1,
                "workflow_runs": [
                    {
                        "id": 100,
                        "name": "CI",
                        "status": "completed",
                        "conclusion": "success",
                        "head_branch": "main",
                        "event": "push",
                        "created_at": "2024-01-01T00:00:00Z",
                        "updated_at": "2024-01-01T00:05:00Z",
                        "html_url": "https://github.com/octocat/Hello-World/actions/runs/100",
                    }
                ],
            }
        )
        result = json.loads(await list_workflow_runs("octocat", "Hello-World"))
        assert result["total_count"] == 1
        assert result["runs"][0]["conclusion"] == "success"

    async def test_filters_by_workflow_id(self, mock_github):
        mock_github.get = AsyncMock(return_value={"total_count": 0, "workflow_runs": []})
        await list_workflow_runs("octocat", "Hello-World", workflow_id="ci.yml")
        call_path = mock_github.get.call_args[0][0]
        assert "workflows/ci.yml/runs" in call_path

    async def test_without_workflow_id(self, mock_github):
        mock_github.get = AsyncMock(return_value={"total_count": 0, "workflow_runs": []})
        await list_workflow_runs("octocat", "Hello-World")
        call_path = mock_github.get.call_args[0][0]
        assert call_path.endswith("/actions/runs")


@patch("github_mcp.tools.actions.github")
class TestTriggerWorkflow:
    async def test_triggers_workflow(self, mock_github):
        mock_github.post = AsyncMock(return_value={"status": "success", "message": "No content"})
        result = json.loads(await trigger_workflow("octocat", "Hello-World", "deploy.yml", "main"))
        assert result["status"] == "success"
        mock_github.post.assert_called_once_with(
            "/repos/octocat/Hello-World/actions/workflows/deploy.yml/dispatches",
            json={"ref": "main"},
        )

    async def test_triggers_with_inputs(self, mock_github):
        mock_github.post = AsyncMock(return_value={"status": "success", "message": "No content"})
        await trigger_workflow("octocat", "Hello-World", "deploy.yml", "main", inputs={"env": "production"})
        payload = mock_github.post.call_args[1]["json"]
        assert payload["inputs"] == {"env": "production"}


@patch("github_mcp.tools.actions.github")
class TestCancelWorkflowRun:
    async def test_cancels_run(self, mock_github):
        mock_github.post = AsyncMock(return_value={"status": "success", "message": "No content"})
        result = json.loads(await cancel_workflow_run("octocat", "Hello-World", 100))
        assert result["status"] == "success"
        mock_github.post.assert_called_once_with("/repos/octocat/Hello-World/actions/runs/100/cancel")
