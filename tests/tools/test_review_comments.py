"""Tests for PR review comment tools."""

import json
from unittest.mock import AsyncMock, patch

import pytest

from github_mcp.exceptions import GitHubMCPError
from github_mcp.tools.review_comments import (
    create_review_comment,
    list_review_comments,
    reply_to_review_comment,
)


SAMPLE_COMMENT = {
    "id": 42,
    "user": {"login": "reviewer1"},
    "body": "Consider renaming this variable.",
    "path": "src/main.py",
    "line": 15,
    "side": "RIGHT",
    "commit_id": "abc1234567890",
    "created_at": "2024-06-01T10:00:00Z",
    "updated_at": "2024-06-01T10:00:00Z",
    "html_url": "https://github.com/octocat/Hello-World/pull/10#discussion_r42",
    "in_reply_to_id": None,
}


@patch("github_mcp.tools.review_comments.github")
class TestListReviewComments:
    async def test_returns_comments(self, mock_github):
        mock_github.get = AsyncMock(return_value=[SAMPLE_COMMENT])
        result = json.loads(await list_review_comments("octocat", "Hello-World", 10))
        assert len(result) == 1
        assert result[0]["id"] == 42
        assert result[0]["path"] == "src/main.py"
        assert result[0]["line"] == 15
        assert result[0]["commit_id"] == "abc1234"

    async def test_passes_sort_and_direction(self, mock_github):
        mock_github.get = AsyncMock(return_value=[])
        await list_review_comments("octocat", "Hello-World", 10, sort="updated", direction="asc")
        call_params = mock_github.get.call_args[1]["params"]
        assert call_params["sort"] == "updated"
        assert call_params["direction"] == "asc"

    async def test_empty_list(self, mock_github):
        mock_github.get = AsyncMock(return_value=[])
        result = json.loads(await list_review_comments("octocat", "Hello-World", 10))
        assert result == []


@patch("github_mcp.tools.review_comments.github")
class TestCreateReviewComment:
    async def test_creates_line_comment(self, mock_github):
        mock_github.post = AsyncMock(return_value=SAMPLE_COMMENT)
        result = json.loads(
            await create_review_comment(
                owner="octocat",
                repo="Hello-World",
                pull_number=10,
                body="Consider renaming this variable.",
                commit_id="abc1234567890",
                path="src/main.py",
                line=15,
            )
        )
        assert result["id"] == 42
        assert result["body"] == "Consider renaming this variable."
        assert result["path"] == "src/main.py"

    async def test_creates_multiline_comment(self, mock_github):
        mock_github.post = AsyncMock(return_value=SAMPLE_COMMENT)
        await create_review_comment(
            owner="octocat",
            repo="Hello-World",
            pull_number=10,
            body="Refactor this block.",
            commit_id="abc1234567890",
            path="src/main.py",
            line=20,
            start_line=15,
            start_side="RIGHT",
        )
        payload = mock_github.post.call_args[1]["json"]
        assert payload["start_line"] == 15
        assert payload["start_side"] == "RIGHT"
        assert payload["line"] == 20

    async def test_creates_file_comment(self, mock_github):
        mock_github.post = AsyncMock(return_value=SAMPLE_COMMENT)
        await create_review_comment(
            owner="octocat",
            repo="Hello-World",
            pull_number=10,
            body="This file needs refactoring.",
            commit_id="abc1234567890",
            path="src/main.py",
            subject_type="file",
        )
        payload = mock_github.post.call_args[1]["json"]
        assert payload["subject_type"] == "file"
        assert "line" not in payload

    async def test_validates_subject_type(self, mock_github):
        with pytest.raises(GitHubMCPError, match="Invalid subject_type"):
            await create_review_comment(
                owner="octocat",
                repo="Hello-World",
                pull_number=10,
                body="test",
                commit_id="abc123",
                path="file.py",
                subject_type="invalid",
            )


@patch("github_mcp.tools.review_comments.github")
class TestReplyToReviewComment:
    async def test_replies_to_comment(self, mock_github):
        reply = {**SAMPLE_COMMENT, "id": 43, "body": "Good point, fixed!", "in_reply_to_id": 42}
        mock_github.post = AsyncMock(return_value=reply)
        result = json.loads(
            await reply_to_review_comment("octocat", "Hello-World", 10, 42, "Good point, fixed!")
        )
        assert result["id"] == 43
        assert result["in_reply_to_id"] == 42
        assert result["body"] == "Good point, fixed!"
        mock_github.post.assert_called_once_with(
            "/repos/octocat/Hello-World/pulls/10/comments/42/replies",
            json={"body": "Good point, fixed!"},
        )
