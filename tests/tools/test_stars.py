"""Tests for star tools."""

import json
from unittest.mock import AsyncMock, patch

import pytest

from github_mcp.exceptions import GitHubMCPError
from github_mcp.tools.stars import (
    list_starred_repos,
    star_repository,
    unstar_repository,
)


@patch("github_mcp.tools.stars.github")
class TestListStarredRepos:
    async def test_returns_authenticated_user_stars(self, mock_github):
        mock_github.get = AsyncMock(
            return_value=[
                {
                    "full_name": "octocat/Hello-World",
                    "description": "My first repo",
                    "language": "Python",
                    "stargazers_count": 100,
                    "html_url": "https://github.com/octocat/Hello-World",
                }
            ]
        )
        result = json.loads(await list_starred_repos())
        assert len(result) == 1
        assert result[0]["full_name"] == "octocat/Hello-World"
        call_path = mock_github.get.call_args[0][0]
        assert call_path == "/user/starred"

    async def test_returns_specific_user_stars(self, mock_github):
        mock_github.get = AsyncMock(return_value=[])
        await list_starred_repos(username="octocat")
        call_path = mock_github.get.call_args[0][0]
        assert call_path == "/users/octocat/starred"

    async def test_validates_direction_enum(self, mock_github):
        with pytest.raises(GitHubMCPError, match="Invalid direction"):
            await list_starred_repos(direction="invalid")


@patch("github_mcp.tools.stars.github")
class TestStarRepository:
    async def test_stars_repo(self, mock_github):
        mock_github.put = AsyncMock(return_value={"status": "success"})
        result = json.loads(await star_repository("octocat", "Hello-World"))
        assert result["status"] == "starred"
        mock_github.put.assert_called_once_with("/user/starred/octocat/Hello-World")


@patch("github_mcp.tools.stars.github")
class TestUnstarRepository:
    async def test_unstars_repo(self, mock_github):
        mock_github.delete = AsyncMock(return_value={"status": "success"})
        result = json.loads(await unstar_repository("octocat", "Hello-World"))
        assert result["status"] == "unstarred"
        mock_github.delete.assert_called_once_with("/user/starred/octocat/Hello-World")
