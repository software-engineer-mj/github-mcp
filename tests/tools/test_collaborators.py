"""Tests for collaborator tools."""

import json
from unittest.mock import AsyncMock, patch

import pytest

from github_mcp.exceptions import GitHubMCPError
from github_mcp.tools.collaborators import (
    add_collaborator,
    list_collaborators,
    remove_collaborator,
)


@patch("github_mcp.tools.collaborators.github")
class TestListCollaborators:
    async def test_returns_collaborators(self, mock_github):
        mock_github.get = AsyncMock(
            return_value=[
                {
                    "login": "contributor",
                    "type": "User",
                    "permissions": {"admin": False, "push": True, "pull": True},
                    "html_url": "https://github.com/contributor",
                }
            ]
        )
        result = json.loads(await list_collaborators("octocat", "Hello-World"))
        assert len(result) == 1
        assert result[0]["login"] == "contributor"
        assert result[0]["permissions"]["push"] is True

    async def test_passes_affiliation_filter(self, mock_github):
        mock_github.get = AsyncMock(return_value=[])
        await list_collaborators("octocat", "Hello-World", affiliation="outside")
        call_params = mock_github.get.call_args[1]["params"]
        assert call_params["affiliation"] == "outside"

    async def test_validates_affiliation_enum(self, mock_github):
        with pytest.raises(GitHubMCPError, match="Invalid affiliation"):
            await list_collaborators("octocat", "Hello-World", affiliation="invalid")


@patch("github_mcp.tools.collaborators.github")
class TestAddCollaborator:
    async def test_adds_collaborator(self, mock_github):
        mock_github.put = AsyncMock(return_value={"status": "success"})
        result = json.loads(await add_collaborator("octocat", "Hello-World", "newuser"))
        assert result["username"] == "newuser"
        assert result["permission"] == "push"
        assert result["status"] == "invitation sent"

    async def test_adds_with_admin_permission(self, mock_github):
        mock_github.put = AsyncMock(return_value={"status": "success"})
        result = json.loads(
            await add_collaborator(
                "octocat",
                "Hello-World",
                "admin-user",
                permission="admin",
            )
        )
        assert result["permission"] == "admin"
        mock_github.put.assert_called_once_with(
            "/repos/octocat/Hello-World/collaborators/admin-user",
            json={"permission": "admin"},
        )

    async def test_validates_permission_enum(self, mock_github):
        with pytest.raises(GitHubMCPError, match="Invalid permission"):
            await add_collaborator("octocat", "Hello-World", "user", permission="invalid")


@patch("github_mcp.tools.collaborators.github")
class TestRemoveCollaborator:
    async def test_removes_collaborator(self, mock_github):
        mock_github.delete = AsyncMock(return_value={"status": "success"})
        result = json.loads(await remove_collaborator("octocat", "Hello-World", "olduser"))
        assert result["username"] == "olduser"
        assert result["status"] == "removed"
        mock_github.delete.assert_called_once_with("/repos/octocat/Hello-World/collaborators/olduser")
