"""Tests for project tools."""

import json
from unittest.mock import AsyncMock, patch

import pytest

from github_mcp.exceptions import GitHubMCPError
from github_mcp.tools.projects import (
    list_org_projects,
    list_repo_projects,
)

SAMPLE_PROJECT = {
    "id": 1,
    "name": "Sprint 1",
    "body": "Current sprint work",
    "state": "open",
    "number": 1,
    "created_at": "2024-01-01T00:00:00Z",
    "updated_at": "2024-01-15T00:00:00Z",
    "html_url": "https://github.com/orgs/myorg/projects/1",
}


@patch("github_mcp.tools.projects.github")
class TestListRepoProjects:
    async def test_returns_projects(self, mock_github):
        mock_github.get = AsyncMock(return_value=[SAMPLE_PROJECT])
        result = json.loads(await list_repo_projects("octocat", "Hello-World"))
        assert len(result) == 1
        assert result[0]["name"] == "Sprint 1"
        assert result[0]["state"] == "open"

    async def test_filters_by_state(self, mock_github):
        mock_github.get = AsyncMock(return_value=[])
        await list_repo_projects("octocat", "Hello-World", state="closed")
        call_params = mock_github.get.call_args[1]["params"]
        assert call_params["state"] == "closed"

    async def test_validates_state_enum(self, mock_github):
        with pytest.raises(GitHubMCPError, match="Invalid state"):
            await list_repo_projects("octocat", "Hello-World", state="invalid")


@patch("github_mcp.tools.projects.github")
class TestListOrgProjects:
    async def test_returns_org_projects(self, mock_github):
        mock_github.get = AsyncMock(return_value=[SAMPLE_PROJECT])
        result = json.loads(await list_org_projects("myorg"))
        assert len(result) == 1
        assert result[0]["name"] == "Sprint 1"
        mock_github.get.assert_called_once_with(
            "/orgs/myorg/projects",
            params={"state": "open", "per_page": 30, "page": 1},
        )

    async def test_validates_state_enum(self, mock_github):
        with pytest.raises(GitHubMCPError, match="Invalid state"):
            await list_org_projects("myorg", state="invalid")
