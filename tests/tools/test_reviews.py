"""Tests for PR review tools."""

import json
from unittest.mock import AsyncMock, patch

import pytest

from github_mcp.exceptions import GitHubMCPError
from github_mcp.tools.reviews import (
    create_pr_review,
    list_pr_reviews,
)


@patch("github_mcp.tools.reviews.github")
class TestCreatePRReview:
    async def test_approves_pr(self, mock_github):
        mock_github.post = AsyncMock(
            return_value={
                "id": 1,
                "state": "APPROVED",
                "body": "LGTM!",
                "html_url": "https://github.com/octocat/Hello-World/pull/10#pullrequestreview-1",
                "user": {"login": "reviewer"},
            }
        )
        result = json.loads(
            await create_pr_review(
                "octocat",
                "Hello-World",
                10,
                "APPROVE",
                body="LGTM!",
            )
        )
        assert result["state"] == "APPROVED"
        assert result["user"] == "reviewer"

    async def test_requests_changes(self, mock_github):
        mock_github.post = AsyncMock(
            return_value={
                "id": 2,
                "state": "CHANGES_REQUESTED",
                "body": "Fix this",
                "html_url": "https://example.com",
                "user": {"login": "reviewer"},
            }
        )
        result = json.loads(
            await create_pr_review(
                "octocat",
                "Hello-World",
                10,
                "REQUEST_CHANGES",
                body="Fix this",
            )
        )
        assert result["state"] == "CHANGES_REQUESTED"

    async def test_event_without_body(self, mock_github):
        mock_github.post = AsyncMock(
            return_value={
                "id": 3,
                "state": "APPROVED",
                "body": "",
                "html_url": "https://example.com",
                "user": {"login": "reviewer"},
            }
        )
        await create_pr_review("octocat", "Hello-World", 10, "APPROVE")
        payload = mock_github.post.call_args[1]["json"]
        assert payload == {"event": "APPROVE"}
        assert "body" not in payload

    async def test_validates_event_enum(self, mock_github):
        with pytest.raises(GitHubMCPError, match="Invalid event"):
            await create_pr_review("octocat", "Hello-World", 10, "INVALID_EVENT")


@patch("github_mcp.tools.reviews.github")
class TestListPRReviews:
    async def test_returns_reviews(self, mock_github):
        mock_github.get = AsyncMock(
            return_value=[
                {
                    "id": 1,
                    "user": {"login": "reviewer1"},
                    "state": "APPROVED",
                    "body": "LGTM",
                    "submitted_at": "2024-01-01T00:00:00Z",
                    "html_url": "https://example.com",
                },
                {
                    "id": 2,
                    "user": {"login": "reviewer2"},
                    "state": "CHANGES_REQUESTED",
                    "body": "Need fixes",
                    "submitted_at": "2024-01-02T00:00:00Z",
                    "html_url": "https://example.com",
                },
            ]
        )
        result = json.loads(await list_pr_reviews("octocat", "Hello-World", 10))
        assert len(result) == 2
        assert result[0]["state"] == "APPROVED"
        assert result[1]["state"] == "CHANGES_REQUESTED"
