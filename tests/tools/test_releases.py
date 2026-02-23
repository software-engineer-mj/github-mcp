"""Tests for release tools."""

import json
from unittest.mock import AsyncMock, patch

from github_mcp.tools.releases import (
    create_release,
    get_latest_release,
    get_release_by_tag,
    list_releases,
)

SAMPLE_RELEASE = {
    "id": 1,
    "tag_name": "v1.0.0",
    "name": "Version 1.0",
    "body": "First release",
    "draft": False,
    "prerelease": False,
    "author": {"login": "octocat"},
    "created_at": "2024-01-01T00:00:00Z",
    "published_at": "2024-01-01T00:00:00Z",
    "html_url": "https://github.com/octocat/Hello-World/releases/tag/v1.0.0",
    "assets": [
        {
            "name": "app-v1.0.0.tar.gz",
            "size": 1024,
            "download_count": 500,
            "browser_download_url": "https://github.com/octocat/Hello-World/releases/download/v1.0.0/app.tar.gz",
        }
    ],
}


@patch("github_mcp.tools.releases.github")
class TestListReleases:
    async def test_returns_releases(self, mock_github):
        mock_github.get = AsyncMock(return_value=[SAMPLE_RELEASE])
        result = json.loads(await list_releases("octocat", "Hello-World"))
        assert len(result) == 1
        assert result[0]["tag_name"] == "v1.0.0"
        assert result[0]["assets_count"] == 1


@patch("github_mcp.tools.releases.github")
class TestGetLatestRelease:
    async def test_returns_latest_with_assets(self, mock_github):
        mock_github.get = AsyncMock(return_value=SAMPLE_RELEASE)
        result = json.loads(await get_latest_release("octocat", "Hello-World"))
        assert result["tag_name"] == "v1.0.0"
        assert result["body"] == "First release"
        assert len(result["assets"]) == 1
        assert result["assets"][0]["download_count"] == 500


@patch("github_mcp.tools.releases.github")
class TestCreateRelease:
    async def test_creates_release(self, mock_github):
        mock_github.post = AsyncMock(
            return_value={
                "id": 2,
                "tag_name": "v2.0.0",
                "name": "Version 2.0",
                "html_url": "https://github.com/octocat/Hello-World/releases/tag/v2.0.0",
                "draft": False,
            }
        )
        result = json.loads(await create_release("octocat", "Hello-World", "v2.0.0", name="Version 2.0"))
        assert result["tag_name"] == "v2.0.0"

    async def test_creates_draft_prerelease(self, mock_github):
        mock_github.post = AsyncMock(
            return_value={
                "id": 3,
                "tag_name": "v3.0.0-rc1",
                "name": "",
                "html_url": "https://example.com",
                "draft": True,
            }
        )
        await create_release(
            "octocat", "Hello-World", "v3.0.0-rc1", draft=True, prerelease=True, generate_release_notes=True
        )
        payload = mock_github.post.call_args[1]["json"]
        assert payload["draft"] is True
        assert payload["prerelease"] is True
        assert payload["generate_release_notes"] is True


@patch("github_mcp.tools.releases.github")
class TestGetReleaseByTag:
    async def test_returns_release_for_tag(self, mock_github):
        mock_github.get = AsyncMock(return_value=SAMPLE_RELEASE)
        result = json.loads(await get_release_by_tag("octocat", "Hello-World", "v1.0.0"))
        assert result["tag_name"] == "v1.0.0"
        assert result["body"] == "First release"
        assert len(result["assets"]) == 1
        assert result["assets"][0]["download_count"] == 500
        mock_github.get.assert_called_once_with("/repos/octocat/Hello-World/releases/tags/v1.0.0")
