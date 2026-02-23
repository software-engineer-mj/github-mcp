"""Tests for user tools."""

import json
from unittest.mock import AsyncMock, patch

from github_mcp.tools.users import (
    get_authenticated_user,
    get_user,
)

SAMPLE_USER = {
    "login": "octocat",
    "name": "The Octocat",
    "email": "octocat@github.com",
    "bio": "GitHub mascot",
    "company": "GitHub",
    "location": "San Francisco",
    "public_repos": 8,
    "followers": 5000,
    "following": 10,
    "created_at": "2011-01-25T00:00:00Z",
    "html_url": "https://github.com/octocat",
    "avatar_url": "https://avatars.githubusercontent.com/u/583231?v=4",
}


@patch("github_mcp.tools.users.github")
class TestGetAuthenticatedUser:
    async def test_returns_user_info(self, mock_github):
        mock_github.get = AsyncMock(return_value=SAMPLE_USER)
        result = json.loads(await get_authenticated_user())
        assert result["login"] == "octocat"
        assert result["name"] == "The Octocat"
        assert result["email"] == "octocat@github.com"
        assert result["followers"] == 5000
        mock_github.get.assert_called_once_with("/user")


@patch("github_mcp.tools.users.github")
class TestGetUser:
    async def test_returns_public_user_info(self, mock_github):
        mock_github.get = AsyncMock(return_value=SAMPLE_USER)
        result = json.loads(await get_user("octocat"))
        assert result["login"] == "octocat"
        assert result["bio"] == "GitHub mascot"
        mock_github.get.assert_called_once_with("/users/octocat")
