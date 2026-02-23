"""Tests for organization tools."""

import json
from unittest.mock import AsyncMock, patch

import pytest

from github_mcp.exceptions import GitHubMCPError
from github_mcp.tools.organizations import (
    get_organization,
    list_org_members,
    list_user_orgs,
)


@patch("github_mcp.tools.organizations.github")
class TestListUserOrgs:
    async def test_returns_orgs(self, mock_github):
        mock_github.get = AsyncMock(
            return_value=[
                {
                    "login": "github",
                    "description": "GitHub organization",
                    "avatar_url": "https://avatars.githubusercontent.com/u/9919?v=4",
                }
            ]
        )
        result = json.loads(await list_user_orgs())
        assert len(result) == 1
        assert result[0]["login"] == "github"


@patch("github_mcp.tools.organizations.github")
class TestGetOrganization:
    async def test_returns_org_details(self, mock_github):
        mock_github.get = AsyncMock(
            return_value={
                "login": "github",
                "name": "GitHub",
                "description": "How people build software",
                "blog": "https://github.com/about",
                "location": "San Francisco, CA",
                "email": "support@github.com",
                "public_repos": 500,
                "followers": 1000,
                "created_at": "2008-04-01T00:00:00Z",
                "html_url": "https://github.com/github",
                "avatar_url": "https://avatars.githubusercontent.com/u/9919?v=4",
            }
        )
        result = json.loads(await get_organization("github"))
        assert result["login"] == "github"
        assert result["public_repos"] == 500

    async def test_uses_cached_endpoint(self, mock_github):
        mock_github.get = AsyncMock(return_value={"login": "github"})
        await get_organization("github")
        mock_github.get.assert_called_once_with("/orgs/github")


@patch("github_mcp.tools.organizations.github")
class TestListOrgMembers:
    async def test_returns_members(self, mock_github):
        mock_github.get = AsyncMock(
            return_value=[
                {
                    "login": "octocat",
                    "type": "User",
                    "html_url": "https://github.com/octocat",
                    "avatar_url": "https://avatars.githubusercontent.com/u/1?v=4",
                }
            ]
        )
        result = json.loads(await list_org_members("github"))
        assert len(result) == 1
        assert result[0]["login"] == "octocat"

    async def test_passes_role_filter(self, mock_github):
        mock_github.get = AsyncMock(return_value=[])
        await list_org_members("github", role="admin")
        call_params = mock_github.get.call_args[1]["params"]
        assert call_params["role"] == "admin"

    async def test_validates_role_enum(self, mock_github):
        with pytest.raises(GitHubMCPError, match="Invalid role"):
            await list_org_members("github", role="invalid")
