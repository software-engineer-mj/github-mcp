"""Tests for search tools."""

import json
from unittest.mock import AsyncMock, patch

import pytest

from github_mcp.exceptions import GitHubMCPError
from github_mcp.tools.search import (
    search_code,
    search_issues,
    search_repositories,
    search_users,
)


@patch("github_mcp.tools.search.github")
class TestSearchRepositories:
    async def test_returns_search_results(self, mock_github):
        mock_github.get = AsyncMock(
            return_value={
                "total_count": 1,
                "items": [
                    {
                        "full_name": "octocat/Hello-World",
                        "description": "A test repo",
                        "language": "Python",
                        "stargazers_count": 100,
                        "forks_count": 50,
                        "updated_at": "2024-01-01T00:00:00Z",
                        "html_url": "https://github.com/octocat/Hello-World",
                    }
                ],
            }
        )
        result = json.loads(await search_repositories("language:python"))
        assert result["total_count"] == 1
        assert result["items"][0]["full_name"] == "octocat/Hello-World"

    async def test_uses_correct_query_param(self, mock_github):
        mock_github.get = AsyncMock(return_value={"total_count": 0, "items": []})
        await search_repositories("fastapi stars:>1000", sort="stars")
        call_params = mock_github.get.call_args[1]["params"]
        assert call_params["q"] == "fastapi stars:>1000"
        assert call_params["sort"] == "stars"

    async def test_validates_order_enum(self, mock_github):
        with pytest.raises(GitHubMCPError, match="Invalid order"):
            await search_repositories("test", order="invalid")


@patch("github_mcp.tools.search.github")
class TestSearchCode:
    async def test_returns_code_results(self, mock_github):
        mock_github.get = AsyncMock(
            return_value={
                "total_count": 1,
                "items": [
                    {
                        "name": "server.py",
                        "path": "src/server.py",
                        "repository": {"full_name": "octocat/Hello-World"},
                        "html_url": "https://github.com/octocat/Hello-World/blob/main/src/server.py",
                    }
                ],
            }
        )
        result = json.loads(await search_code("def main repo:octocat/Hello-World"))
        assert result["total_count"] == 1
        assert result["items"][0]["path"] == "src/server.py"


@patch("github_mcp.tools.search.github")
class TestSearchIssues:
    async def test_returns_issue_results(self, mock_github):
        mock_github.get = AsyncMock(
            return_value={
                "total_count": 1,
                "items": [
                    {
                        "number": 1,
                        "title": "Bug report",
                        "state": "open",
                        "user": {"login": "octocat"},
                        "repository_url": "https://api.github.com/repos/octocat/Hello-World",
                        "created_at": "2024-01-01T00:00:00Z",
                        "html_url": "https://github.com/octocat/Hello-World/issues/1",
                    }
                ],
            }
        )
        result = json.loads(await search_issues("is:open is:issue label:bug"))
        assert result["total_count"] == 1
        assert result["items"][0]["repository_url"] == "octocat/Hello-World"

    async def test_detects_pull_requests(self, mock_github):
        mock_github.get = AsyncMock(
            return_value={
                "total_count": 1,
                "items": [
                    {
                        "number": 2,
                        "title": "Feature PR",
                        "state": "open",
                        "user": {"login": "dev"},
                        "repository_url": "https://api.github.com/repos/octocat/Hello-World",
                        "pull_request": {"url": "..."},
                        "created_at": "2024-01-01T00:00:00Z",
                        "html_url": "https://github.com/octocat/Hello-World/pull/2",
                    }
                ],
            }
        )
        result = json.loads(await search_issues("is:pr"))
        assert result["items"][0]["is_pull_request"] is True

    async def test_validates_order_enum(self, mock_github):
        with pytest.raises(GitHubMCPError, match="Invalid order"):
            await search_issues("test", order="invalid")


@patch("github_mcp.tools.search.github")
class TestSearchUsers:
    async def test_returns_user_results(self, mock_github):
        mock_github.get = AsyncMock(
            return_value={
                "total_count": 1,
                "items": [
                    {
                        "login": "octocat",
                        "type": "User",
                        "html_url": "https://github.com/octocat",
                        "avatar_url": "https://avatars.githubusercontent.com/u/1?v=4",
                    }
                ],
            }
        )
        result = json.loads(await search_users("octocat"))
        assert result["total_count"] == 1
        assert result["items"][0]["login"] == "octocat"

    async def test_validates_order_enum(self, mock_github):
        with pytest.raises(GitHubMCPError, match="Invalid order"):
            await search_users("test", order="invalid")
