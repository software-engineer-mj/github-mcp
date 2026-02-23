"""Tests for webhook tools."""

import json
from unittest.mock import AsyncMock, patch

from github_mcp.tools.webhooks import (
    create_webhook,
    delete_webhook,
    list_webhooks,
)


@patch("github_mcp.tools.webhooks.github")
class TestListWebhooks:
    async def test_returns_webhooks(self, mock_github):
        mock_github.get = AsyncMock(
            return_value=[
                {
                    "id": 1,
                    "name": "web",
                    "active": True,
                    "events": ["push"],
                    "config": {"url": "https://example.com/hook", "content_type": "json"},
                    "created_at": "2024-01-01T00:00:00Z",
                    "updated_at": "2024-01-01T00:00:00Z",
                }
            ]
        )
        result = json.loads(await list_webhooks("octocat", "Hello-World"))
        assert len(result) == 1
        assert result[0]["url"] == "https://example.com/hook"
        assert result[0]["events"] == ["push"]


@patch("github_mcp.tools.webhooks.github")
class TestCreateWebhook:
    async def test_creates_webhook(self, mock_github):
        mock_github.post = AsyncMock(
            return_value={
                "id": 2,
                "active": True,
                "events": ["push", "pull_request"],
                "config": {"url": "https://example.com/hook"},
            }
        )
        result = json.loads(
            await create_webhook(
                "octocat",
                "Hello-World",
                "https://example.com/hook",
                events=["push", "pull_request"],
            )
        )
        assert result["id"] == 2
        assert result["events"] == ["push", "pull_request"]

    async def test_default_events(self, mock_github):
        mock_github.post = AsyncMock(
            return_value={
                "id": 3,
                "active": True,
                "events": ["push"],
                "config": {"url": "https://example.com/hook"},
            }
        )
        await create_webhook("octocat", "Hello-World", "https://example.com/hook")
        payload = mock_github.post.call_args[1]["json"]
        assert payload["events"] == ["push"]


@patch("github_mcp.tools.webhooks.github")
class TestDeleteWebhook:
    async def test_deletes_webhook(self, mock_github):
        mock_github.delete = AsyncMock(return_value={"status": "success"})
        result = json.loads(await delete_webhook("octocat", "Hello-World", 1))
        assert result["hook_id"] == 1
        assert result["status"] == "deleted"
