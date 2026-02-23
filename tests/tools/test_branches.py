"""Tests for branch tools."""

import json
from unittest.mock import AsyncMock, patch

from github_mcp.tools.branches import (
    create_branch,
    delete_branch,
    list_branches,
)


@patch("github_mcp.tools.branches.github")
class TestListBranches:
    async def test_returns_branches(self, mock_github):
        mock_github.get = AsyncMock(
            return_value=[
                {"name": "main", "commit": {"sha": "abc1234567890"}, "protected": True},
                {"name": "develop", "commit": {"sha": "def5678901234"}, "protected": False},
            ]
        )
        result = json.loads(await list_branches("octocat", "Hello-World"))
        assert len(result) == 2
        assert result[0]["name"] == "main"
        assert result[0]["sha"] == "abc1234"  # truncated
        assert result[0]["protected"] is True


@patch("github_mcp.tools.branches.github")
class TestCreateBranch:
    async def test_creates_from_specified_branch(self, mock_github):
        mock_github.get = AsyncMock(
            return_value={
                "commit": {"sha": "abc1234567890"},
            }
        )
        mock_github.post = AsyncMock(
            return_value={
                "object": {"sha": "abc1234567890"},
            }
        )
        result = json.loads(await create_branch("octocat", "Hello-World", "feature", from_branch="main"))
        assert result["branch"] == "feature"
        assert result["status"] == "created"
        mock_github.post.assert_called_once_with(
            "/repos/octocat/Hello-World/git/refs",
            json={"ref": "refs/heads/feature", "sha": "abc1234567890"},
        )

    async def test_creates_from_default_branch(self, mock_github):
        # First call: get for repo info (default branch), second: get for branch SHA
        mock_github.get = AsyncMock(side_effect=[
            {"default_branch": "main"},
            {"commit": {"sha": "abc1234567890"}},
        ])
        mock_github.post = AsyncMock(return_value={"object": {"sha": "abc1234567890"}})

        await create_branch("octocat", "Hello-World", "hotfix")
        assert mock_github.get.call_count == 2
        mock_github.get.assert_any_call("/repos/octocat/Hello-World")
        mock_github.get.assert_any_call("/repos/octocat/Hello-World/branches/main")


@patch("github_mcp.tools.branches.github")
class TestDeleteBranch:
    async def test_deletes_branch(self, mock_github):
        mock_github.delete = AsyncMock(return_value={"status": "success"})
        result = json.loads(await delete_branch("octocat", "Hello-World", "feature"))
        assert result["branch"] == "feature"
        assert result["status"] == "deleted"
        mock_github.delete.assert_called_once_with("/repos/octocat/Hello-World/git/refs/heads/feature")
