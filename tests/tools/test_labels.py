"""Tests for label tools."""

import json
from unittest.mock import AsyncMock, patch

from github_mcp.tools.labels import (
    create_label,
    delete_label,
    list_labels,
)


@patch("github_mcp.tools.labels.github")
class TestListLabels:
    async def test_returns_labels(self, mock_github):
        mock_github.get = AsyncMock(
            return_value=[
                {"name": "bug", "color": "d73a4a", "description": "Something isn't working"},
                {"name": "enhancement", "color": "a2eeef", "description": "New feature"},
            ]
        )
        result = json.loads(await list_labels("octocat", "Hello-World"))
        assert len(result) == 2
        assert result[0]["name"] == "bug"
        assert result[0]["color"] == "d73a4a"


@patch("github_mcp.tools.labels.github")
class TestCreateLabel:
    async def test_creates_label(self, mock_github):
        mock_github.post = AsyncMock(
            return_value={
                "name": "urgent",
                "color": "ff0000",
                "description": "Needs immediate attention",
            }
        )
        result = json.loads(
            await create_label(
                "octocat",
                "Hello-World",
                "urgent",
                "ff0000",
                "Needs immediate attention",
            )
        )
        assert result["name"] == "urgent"
        assert result["color"] == "ff0000"


@patch("github_mcp.tools.labels.github")
class TestDeleteLabel:
    async def test_deletes_label(self, mock_github):
        mock_github.delete = AsyncMock(return_value={"status": "success"})
        result = json.loads(await delete_label("octocat", "Hello-World", "old-label"))
        assert result["name"] == "old-label"
        assert result["status"] == "deleted"
        mock_github.delete.assert_called_once_with("/repos/octocat/Hello-World/labels/old-label")
