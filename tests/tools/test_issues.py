"""Tests for issue tools."""

import json
from unittest.mock import AsyncMock, patch

import pytest

from github_mcp.exceptions import GitHubMCPError
from github_mcp.tools.issues import (
    create_issue,
    create_issue_comment,
    get_issue,
    list_issue_comments,
    list_issues,
    update_issue,
)

SAMPLE_ISSUE = {
    "number": 1,
    "title": "Found a bug",
    "state": "open",
    "body": "Something is broken",
    "user": {"login": "octocat"},
    "labels": [{"name": "bug"}],
    "assignees": [{"login": "octocat"}],
    "milestone": {"title": "v1.0"},
    "comments": 3,
    "created_at": "2024-01-01T00:00:00Z",
    "updated_at": "2024-01-02T00:00:00Z",
    "closed_at": None,
    "html_url": "https://github.com/octocat/Hello-World/issues/1",
}


@patch("github_mcp.tools.issues.github")
class TestListIssues:
    async def test_returns_issues_excluding_prs(self, mock_github):
        pr_item = {**SAMPLE_ISSUE, "number": 2, "pull_request": {"url": "..."}}
        mock_github.get = AsyncMock(return_value=[SAMPLE_ISSUE, pr_item])
        result = json.loads(await list_issues("octocat", "Hello-World"))
        assert len(result) == 1
        assert result[0]["number"] == 1

    async def test_passes_filter_params(self, mock_github):
        mock_github.get = AsyncMock(return_value=[])
        await list_issues("octocat", "Hello-World", state="closed", labels="bug,urgent")
        call_params = mock_github.get.call_args[1]["params"]
        assert call_params["state"] == "closed"
        assert call_params["labels"] == "bug,urgent"

    async def test_validates_state_enum(self, mock_github):
        with pytest.raises(GitHubMCPError, match="Invalid state"):
            await list_issues("octocat", "Hello-World", state="invalid")

    async def test_validates_sort_enum(self, mock_github):
        with pytest.raises(GitHubMCPError, match="Invalid sort"):
            await list_issues("octocat", "Hello-World", sort="invalid")

    async def test_validates_direction_enum(self, mock_github):
        with pytest.raises(GitHubMCPError, match="Invalid direction"):
            await list_issues("octocat", "Hello-World", direction="invalid")


@patch("github_mcp.tools.issues.github")
class TestGetIssue:
    async def test_returns_issue_details(self, mock_github):
        mock_github.get = AsyncMock(return_value=SAMPLE_ISSUE)
        result = json.loads(await get_issue("octocat", "Hello-World", 1))
        assert result["number"] == 1
        assert result["title"] == "Found a bug"
        assert result["body"] == "Something is broken"
        assert result["milestone"] == "v1.0"
        assert result["labels"] == ["bug"]


@patch("github_mcp.tools.issues.github")
class TestCreateIssue:
    async def test_creates_issue(self, mock_github):
        mock_github.post = AsyncMock(
            return_value={
                "number": 42,
                "title": "New issue",
                "html_url": "https://github.com/octocat/Hello-World/issues/42",
            }
        )
        result = json.loads(await create_issue("octocat", "Hello-World", "New issue", body="Details"))
        assert result["number"] == 42
        mock_github.post.assert_called_once_with(
            "/repos/octocat/Hello-World/issues",
            json={"title": "New issue", "body": "Details"},
        )

    async def test_creates_issue_with_labels_and_assignees(self, mock_github):
        mock_github.post = AsyncMock(
            return_value={
                "number": 43,
                "title": "Bug",
                "html_url": "https://github.com/octocat/Hello-World/issues/43",
            }
        )
        await create_issue("octocat", "Hello-World", "Bug", labels=["bug"], assignees=["octocat"])
        payload = mock_github.post.call_args[1]["json"]
        assert payload["labels"] == ["bug"]
        assert payload["assignees"] == ["octocat"]


@patch("github_mcp.tools.issues.github")
class TestUpdateIssue:
    async def test_updates_issue_state(self, mock_github):
        mock_github.patch = AsyncMock(
            return_value={
                "number": 1,
                "title": "Found a bug",
                "state": "closed",
                "html_url": "https://github.com/octocat/Hello-World/issues/1",
            }
        )
        result = json.loads(await update_issue("octocat", "Hello-World", 1, state="closed"))
        assert result["state"] == "closed"

    async def test_only_sends_provided_fields(self, mock_github):
        mock_github.patch = AsyncMock(
            return_value={
                "number": 1,
                "title": "Updated",
                "state": "open",
                "html_url": "https://github.com/octocat/Hello-World/issues/1",
            }
        )
        await update_issue("octocat", "Hello-World", 1, title="Updated")
        payload = mock_github.patch.call_args[1]["json"]
        assert payload == {"title": "Updated"}
        assert "body" not in payload
        assert "state" not in payload

    async def test_validates_state_enum(self, mock_github):
        with pytest.raises(GitHubMCPError, match="Invalid state"):
            await update_issue("octocat", "Hello-World", 1, state="invalid")


@patch("github_mcp.tools.issues.github")
class TestListIssueComments:
    async def test_returns_comments(self, mock_github):
        mock_github.get = AsyncMock(
            return_value=[
                {
                    "id": 100,
                    "user": {"login": "octocat"},
                    "body": "Great idea!",
                    "created_at": "2024-01-01T00:00:00Z",
                    "updated_at": "2024-01-01T00:00:00Z",
                    "html_url": "https://github.com/octocat/Hello-World/issues/1#issuecomment-100",
                }
            ]
        )
        result = json.loads(await list_issue_comments("octocat", "Hello-World", 1))
        assert len(result) == 1
        assert result[0]["author"] == "octocat"
        assert result[0]["body"] == "Great idea!"


@patch("github_mcp.tools.issues.github")
class TestCreateIssueComment:
    async def test_creates_comment(self, mock_github):
        mock_github.post = AsyncMock(
            return_value={
                "id": 101,
                "html_url": "https://github.com/octocat/Hello-World/issues/1#issuecomment-101",
                "body": "Working on it",
            }
        )
        result = json.loads(await create_issue_comment("octocat", "Hello-World", 1, "Working on it"))
        assert result["id"] == 101
        mock_github.post.assert_called_once_with(
            "/repos/octocat/Hello-World/issues/1/comments",
            json={"body": "Working on it"},
        )
