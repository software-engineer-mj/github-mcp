"""Tests for commit status and check run tools."""

import json
from unittest.mock import AsyncMock, patch

import pytest

from github_mcp.exceptions import GitHubMCPError
from github_mcp.tools.commit_statuses import (
    create_commit_status,
    get_check_run,
    list_check_runs,
    list_commit_statuses,
)


SAMPLE_STATUS = {
    "id": 1,
    "state": "success",
    "context": "ci/tests",
    "description": "All tests passed",
    "target_url": "https://ci.example.com/build/1",
    "creator": {"login": "ci-bot"},
    "created_at": "2024-06-01T10:00:00Z",
    "updated_at": "2024-06-01T10:05:00Z",
}

SAMPLE_CHECK_RUN = {
    "id": 100,
    "name": "build",
    "status": "completed",
    "conclusion": "success",
    "started_at": "2024-06-01T10:00:00Z",
    "completed_at": "2024-06-01T10:05:00Z",
    "html_url": "https://github.com/octocat/Hello-World/runs/100",
    "app": {"name": "GitHub Actions"},
    "output": {
        "title": "Build succeeded",
        "summary": "All 42 tests passed",
        "text": "Detailed output here",
        "annotations_count": 0,
    },
}


@patch("github_mcp.tools.commit_statuses.github")
class TestListCommitStatuses:
    async def test_returns_statuses(self, mock_github):
        mock_github.get = AsyncMock(return_value=[SAMPLE_STATUS])
        result = json.loads(await list_commit_statuses("octocat", "Hello-World", "abc123"))
        assert len(result) == 1
        assert result[0]["state"] == "success"
        assert result[0]["context"] == "ci/tests"
        assert result[0]["creator"] == "ci-bot"

    async def test_empty_statuses(self, mock_github):
        mock_github.get = AsyncMock(return_value=[])
        result = json.loads(await list_commit_statuses("octocat", "Hello-World", "abc123"))
        assert result == []

    async def test_passes_pagination(self, mock_github):
        mock_github.get = AsyncMock(return_value=[])
        await list_commit_statuses("octocat", "Hello-World", "main", per_page=50, page=2)
        call_params = mock_github.get.call_args[1]["params"]
        assert call_params["per_page"] == 50
        assert call_params["page"] == 2


@patch("github_mcp.tools.commit_statuses.github")
class TestCreateCommitStatus:
    async def test_creates_success_status(self, mock_github):
        mock_github.post = AsyncMock(return_value=SAMPLE_STATUS)
        result = json.loads(
            await create_commit_status(
                "octocat", "Hello-World", "abc123", "success",
                context="ci/tests", description="All tests passed",
                target_url="https://ci.example.com/build/1",
            )
        )
        assert result["state"] == "success"
        assert result["context"] == "ci/tests"
        mock_github.post.assert_called_once()
        payload = mock_github.post.call_args[1]["json"]
        assert payload["state"] == "success"
        assert payload["target_url"] == "https://ci.example.com/build/1"

    async def test_creates_minimal_status(self, mock_github):
        mock_github.post = AsyncMock(return_value=SAMPLE_STATUS)
        await create_commit_status("octocat", "Hello-World", "abc123", "pending")
        payload = mock_github.post.call_args[1]["json"]
        assert payload == {"state": "pending", "context": "default"}

    async def test_validates_state(self, mock_github):
        with pytest.raises(GitHubMCPError, match="Invalid state"):
            await create_commit_status("octocat", "Hello-World", "abc123", "invalid")


@patch("github_mcp.tools.commit_statuses.github")
class TestListCheckRuns:
    async def test_returns_check_runs(self, mock_github):
        mock_github.get = AsyncMock(
            return_value={"total_count": 1, "check_runs": [SAMPLE_CHECK_RUN]}
        )
        result = json.loads(await list_check_runs("octocat", "Hello-World", "main"))
        assert result["total_count"] == 1
        assert len(result["check_runs"]) == 1
        assert result["check_runs"][0]["name"] == "build"
        assert result["check_runs"][0]["conclusion"] == "success"
        assert result["check_runs"][0]["app"] == "GitHub Actions"

    async def test_filters_by_status(self, mock_github):
        mock_github.get = AsyncMock(return_value={"total_count": 0, "check_runs": []})
        await list_check_runs("octocat", "Hello-World", "main", status="completed")
        call_params = mock_github.get.call_args[1]["params"]
        assert call_params["status"] == "completed"

    async def test_filters_by_check_name(self, mock_github):
        mock_github.get = AsyncMock(return_value={"total_count": 0, "check_runs": []})
        await list_check_runs("octocat", "Hello-World", "main", check_name="lint")
        call_params = mock_github.get.call_args[1]["params"]
        assert call_params["check_name"] == "lint"

    async def test_validates_status_filter(self, mock_github):
        with pytest.raises(GitHubMCPError, match="Invalid status"):
            await list_check_runs("octocat", "Hello-World", "main", status="invalid")


@patch("github_mcp.tools.commit_statuses.github")
class TestGetCheckRun:
    async def test_returns_check_run_detail(self, mock_github):
        mock_github.get = AsyncMock(return_value=SAMPLE_CHECK_RUN)
        result = json.loads(await get_check_run("octocat", "Hello-World", 100))
        assert result["id"] == 100
        assert result["name"] == "build"
        assert result["output"]["title"] == "Build succeeded"
        assert result["output"]["annotations_count"] == 0
        mock_github.get.assert_called_once_with("/repos/octocat/Hello-World/check-runs/100")
