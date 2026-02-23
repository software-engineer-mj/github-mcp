"""Tests for tag tools."""

import json
from unittest.mock import AsyncMock, patch

from github_mcp.tools.tags import get_tag, list_tags

SAMPLE_TAG = {
    "name": "v1.0.0",
    "commit": {"sha": "abc1234567890"},
    "tarball_url": "https://api.github.com/repos/octocat/Hello-World/tarball/v1.0.0",
    "zipball_url": "https://api.github.com/repos/octocat/Hello-World/zipball/v1.0.0",
}


@patch("github_mcp.tools.tags.github")
class TestListTags:
    async def test_returns_tags(self, mock_github):
        mock_github.get = AsyncMock(return_value=[SAMPLE_TAG])
        result = json.loads(await list_tags("octocat", "Hello-World"))
        assert len(result) == 1
        assert result[0]["name"] == "v1.0.0"
        assert result[0]["sha"] == "abc1234"

    async def test_passes_pagination_params(self, mock_github):
        mock_github.get = AsyncMock(return_value=[])
        await list_tags("octocat", "Hello-World", per_page=10, page=2)
        call_params = mock_github.get.call_args[1]["params"]
        assert call_params["per_page"] == 10
        assert call_params["page"] == 2


@patch("github_mcp.tools.tags.github")
class TestGetTag:
    async def test_returns_annotated_tag(self, mock_github):
        mock_github.get = AsyncMock(
            return_value={
                "tag": "v1.0.0",
                "sha": "abc123def456",
                "message": "Release v1.0.0",
                "tagger": {
                    "name": "Octocat",
                    "email": "octocat@github.com",
                    "date": "2024-01-01T00:00:00Z",
                },
                "object": {"type": "commit", "sha": "def456abc789"},
            }
        )
        result = json.loads(await get_tag("octocat", "Hello-World", "abc123def456"))
        assert result["tag"] == "v1.0.0"
        assert result["message"] == "Release v1.0.0"
        assert result["tagger"]["name"] == "Octocat"
        assert result["object"]["type"] == "commit"
        mock_github.get.assert_called_once_with("/repos/octocat/Hello-World/git/tags/abc123def456")
