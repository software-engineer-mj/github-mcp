"""Tests for Projects V2 tools."""

import json
from unittest.mock import AsyncMock, patch

import pytest

from github_mcp.exceptions import GitHubMCPError
from github_mcp.tools.projects_v2 import (
    get_project_v2,
    list_project_v2_items,
    list_projects_v2,
)


@patch("github_mcp.tools.projects_v2.github")
class TestListProjectsV2:
    async def test_returns_org_projects(self, mock_github):
        mock_github.graphql = AsyncMock(
            return_value={
                "organization": {
                    "projectsV2": {
                        "nodes": [
                            {
                                "id": "PVT_123",
                                "number": 1,
                                "title": "Sprint Board",
                                "shortDescription": "Current sprint",
                                "public": True,
                                "closed": False,
                                "createdAt": "2024-01-01T00:00:00Z",
                                "updatedAt": "2024-01-15T00:00:00Z",
                                "url": "https://github.com/orgs/myorg/projects/1",
                            }
                        ]
                    }
                }
            }
        )
        result = json.loads(await list_projects_v2("myorg"))
        assert len(result) == 1
        assert result[0]["title"] == "Sprint Board"
        assert result[0]["number"] == 1

    async def test_returns_user_projects(self, mock_github):
        mock_github.graphql = AsyncMock(return_value={"user": {"projectsV2": {"nodes": []}}})
        result = json.loads(await list_projects_v2("octocat", owner_type="user"))
        assert result == []

    async def test_validates_owner_type(self, mock_github):
        with pytest.raises(GitHubMCPError, match="Invalid owner_type"):
            await list_projects_v2("myorg", owner_type="invalid")

    async def test_clamps_first_parameter(self, mock_github):
        mock_github.graphql = AsyncMock(return_value={"organization": {"projectsV2": {"nodes": []}}})
        await list_projects_v2("myorg", first=200)
        call_vars = mock_github.graphql.call_args[1]["variables"]
        assert call_vars["first"] == 100


@patch("github_mcp.tools.projects_v2.github")
class TestGetProjectV2:
    async def test_returns_project_details(self, mock_github):
        mock_github.graphql = AsyncMock(
            return_value={
                "organization": {
                    "projectV2": {
                        "id": "PVT_123",
                        "number": 1,
                        "title": "Sprint Board",
                        "shortDescription": "Current sprint",
                        "readme": "## Sprint Goals\n...",
                        "public": True,
                        "closed": False,
                        "createdAt": "2024-01-01T00:00:00Z",
                        "updatedAt": "2024-01-15T00:00:00Z",
                        "items": {"totalCount": 42},
                        "url": "https://github.com/orgs/myorg/projects/1",
                    }
                }
            }
        )
        result = json.loads(await get_project_v2("myorg", 1))
        assert result["title"] == "Sprint Board"
        assert result["items_count"] == 42
        assert result["readme"] == "## Sprint Goals\n..."

    async def test_validates_owner_type(self, mock_github):
        with pytest.raises(GitHubMCPError, match="Invalid owner_type"):
            await get_project_v2("myorg", 1, owner_type="invalid")


@patch("github_mcp.tools.projects_v2.github")
class TestListProjectV2Items:
    async def test_returns_items(self, mock_github):
        mock_github.graphql = AsyncMock(
            return_value={
                "organization": {
                    "projectV2": {
                        "items": {
                            "nodes": [
                                {
                                    "id": "PVTI_1",
                                    "type": "ISSUE",
                                    "createdAt": "2024-01-01T00:00:00Z",
                                    "updatedAt": "2024-01-02T00:00:00Z",
                                    "content": {
                                        "number": 42,
                                        "title": "Fix bug",
                                        "state": "OPEN",
                                        "url": "https://github.com/myorg/repo/issues/42",
                                    },
                                }
                            ]
                        }
                    }
                }
            }
        )
        result = json.loads(await list_project_v2_items("myorg", 1))
        assert len(result) == 1
        assert result[0]["type"] == "ISSUE"
        assert result[0]["content"]["number"] == 42

    async def test_handles_draft_items(self, mock_github):
        mock_github.graphql = AsyncMock(
            return_value={
                "organization": {
                    "projectV2": {
                        "items": {
                            "nodes": [
                                {
                                    "id": "PVTI_2",
                                    "type": "DRAFT_ISSUE",
                                    "createdAt": "2024-01-01T00:00:00Z",
                                    "updatedAt": "2024-01-01T00:00:00Z",
                                    "content": {
                                        "title": "Draft task",
                                        "body": "To be done",
                                    },
                                }
                            ]
                        }
                    }
                }
            }
        )
        result = json.loads(await list_project_v2_items("myorg", 1))
        assert result[0]["type"] == "DRAFT_ISSUE"
        assert result[0]["content"]["title"] == "Draft task"
        assert result[0]["content"]["body"] == "To be done"

    async def test_validates_owner_type(self, mock_github):
        with pytest.raises(GitHubMCPError, match="Invalid owner_type"):
            await list_project_v2_items("myorg", 1, owner_type="invalid")
