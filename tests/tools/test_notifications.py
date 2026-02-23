"""Tests for notification tools."""

import json
from unittest.mock import AsyncMock, patch

from github_mcp.tools.notifications import (
    list_notifications,
    mark_notifications_read,
    mark_thread_read,
)


@patch("github_mcp.tools.notifications.github")
class TestListNotifications:
    async def test_returns_notifications(self, mock_github):
        mock_github.get = AsyncMock(
            return_value=[
                {
                    "id": "1",
                    "reason": "mention",
                    "unread": True,
                    "subject": {"type": "Issue", "title": "Bug report"},
                    "repository": {"full_name": "octocat/Hello-World"},
                    "updated_at": "2024-01-01T00:00:00Z",
                }
            ]
        )
        result = json.loads(await list_notifications())
        assert len(result) == 1
        assert result[0]["reason"] == "mention"
        assert result[0]["subject_type"] == "Issue"
        assert result[0]["subject_title"] == "Bug report"

    async def test_passes_filter_params(self, mock_github):
        mock_github.get = AsyncMock(return_value=[])
        await list_notifications(all=True, participating=True)
        call_params = mock_github.get.call_args[1]["params"]
        assert call_params["all"] == "true"
        assert call_params["participating"] == "true"


@patch("github_mcp.tools.notifications.github")
class TestMarkNotificationsRead:
    async def test_marks_all_read(self, mock_github):
        mock_github.put = AsyncMock(return_value={"status": "success"})
        result = json.loads(await mark_notifications_read())
        assert result["status"] == "success"
        mock_github.put.assert_called_once_with("/notifications", json={})

    async def test_marks_read_with_timestamp(self, mock_github):
        mock_github.put = AsyncMock(return_value={"status": "success"})
        await mark_notifications_read(last_read_at="2024-01-01T00:00:00Z")
        payload = mock_github.put.call_args[1]["json"]
        assert payload["last_read_at"] == "2024-01-01T00:00:00Z"


@patch("github_mcp.tools.notifications.github")
class TestMarkThreadRead:
    async def test_marks_thread_read(self, mock_github):
        mock_github.patch = AsyncMock(return_value={"status": "success"})
        result = json.loads(await mark_thread_read("12345"))
        assert result["thread_id"] == "12345"
        assert result["status"] == "read"
        mock_github.patch.assert_called_once_with("/notifications/threads/12345")
