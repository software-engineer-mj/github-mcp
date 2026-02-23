"""Tests for pull request tools."""

import json
from unittest.mock import AsyncMock, patch

import pytest

from github_mcp.exceptions import GitHubMCPError
from github_mcp.tools.pull_requests import (
    create_pull_request,
    get_pull_request,
    list_pr_commits,
    list_pr_files,
    list_pull_requests,
    merge_pull_request,
    update_pull_request,
    update_pull_request_branch,
)

SAMPLE_PR = {
    "number": 10,
    "title": "Add feature",
    "state": "open",
    "body": "Adds a new feature",
    "user": {"login": "contributor"},
    "head": {"ref": "feature-branch"},
    "base": {"ref": "main"},
    "draft": False,
    "mergeable": True,
    "merged": False,
    "merge_commit_sha": None,
    "additions": 50,
    "deletions": 10,
    "changed_files": 3,
    "comments": 2,
    "review_comments": 1,
    "created_at": "2024-01-01T00:00:00Z",
    "updated_at": "2024-01-02T00:00:00Z",
    "merged_at": None,
    "html_url": "https://github.com/octocat/Hello-World/pull/10",
}


@patch("github_mcp.tools.pull_requests.github")
class TestListPullRequests:
    async def test_returns_pr_list(self, mock_github):
        mock_github.get = AsyncMock(return_value=[SAMPLE_PR])
        result = json.loads(await list_pull_requests("octocat", "Hello-World"))
        assert len(result) == 1
        assert result[0]["number"] == 10
        assert result[0]["head"] == "feature-branch"
        assert result[0]["base"] == "main"

    async def test_passes_filter_params(self, mock_github):
        mock_github.get = AsyncMock(return_value=[])
        await list_pull_requests("octocat", "Hello-World", state="closed", base="main")
        call_params = mock_github.get.call_args[1]["params"]
        assert call_params["state"] == "closed"
        assert call_params["base"] == "main"

    async def test_validates_state_enum(self, mock_github):
        with pytest.raises(GitHubMCPError, match="Invalid state"):
            await list_pull_requests("octocat", "Hello-World", state="invalid")

    async def test_validates_sort_enum(self, mock_github):
        with pytest.raises(GitHubMCPError, match="Invalid sort"):
            await list_pull_requests("octocat", "Hello-World", sort="invalid")

    async def test_validates_direction_enum(self, mock_github):
        with pytest.raises(GitHubMCPError, match="Invalid direction"):
            await list_pull_requests("octocat", "Hello-World", direction="invalid")


@patch("github_mcp.tools.pull_requests.github")
class TestGetPullRequest:
    async def test_returns_pr_details(self, mock_github):
        mock_github.get = AsyncMock(return_value=SAMPLE_PR)
        result = json.loads(await get_pull_request("octocat", "Hello-World", 10))
        assert result["number"] == 10
        assert result["additions"] == 50
        assert result["deletions"] == 10
        assert result["mergeable"] is True


@patch("github_mcp.tools.pull_requests.github")
class TestCreatePullRequest:
    async def test_creates_pr(self, mock_github):
        mock_github.post = AsyncMock(
            return_value={
                "number": 11,
                "title": "New PR",
                "html_url": "https://github.com/octocat/Hello-World/pull/11",
                "state": "open",
            }
        )
        result = json.loads(
            await create_pull_request("octocat", "Hello-World", "New PR", "feature", "main", body="Description")
        )
        assert result["number"] == 11
        payload = mock_github.post.call_args[1]["json"]
        assert payload["head"] == "feature"
        assert payload["base"] == "main"
        assert payload["draft"] is False


@patch("github_mcp.tools.pull_requests.github")
class TestUpdatePullRequest:
    async def test_updates_pr_title(self, mock_github):
        mock_github.patch = AsyncMock(
            return_value={
                "number": 10,
                "title": "Updated PR",
                "state": "open",
                "html_url": "https://github.com/octocat/Hello-World/pull/10",
            }
        )
        result = json.loads(await update_pull_request("octocat", "Hello-World", 10, title="Updated PR"))
        assert result["title"] == "Updated PR"

    async def test_only_sends_provided_fields(self, mock_github):
        mock_github.patch = AsyncMock(
            return_value={
                "number": 10,
                "title": "PR",
                "state": "closed",
                "html_url": "https://github.com/octocat/Hello-World/pull/10",
            }
        )
        await update_pull_request("octocat", "Hello-World", 10, state="closed")
        payload = mock_github.patch.call_args[1]["json"]
        assert payload == {"state": "closed"}

    async def test_validates_state_enum(self, mock_github):
        with pytest.raises(GitHubMCPError, match="Invalid state"):
            await update_pull_request("octocat", "Hello-World", 10, state="invalid")


@patch("github_mcp.tools.pull_requests.github")
class TestMergePullRequest:
    async def test_merges_pr(self, mock_github):
        mock_github.put = AsyncMock(
            return_value={
                "merged": True,
                "message": "Pull Request successfully merged",
                "sha": "abc1234",
            }
        )
        result = json.loads(await merge_pull_request("octocat", "Hello-World", 10))
        assert result["merged"] is True

    async def test_squash_merge(self, mock_github):
        mock_github.put = AsyncMock(
            return_value={
                "merged": True,
                "message": "Merged",
                "sha": "def5678",
            }
        )
        await merge_pull_request("octocat", "Hello-World", 10, merge_method="squash")
        payload = mock_github.put.call_args[1]["json"]
        assert payload["merge_method"] == "squash"

    async def test_validates_merge_method_enum(self, mock_github):
        with pytest.raises(GitHubMCPError, match="Invalid merge_method"):
            await merge_pull_request("octocat", "Hello-World", 10, merge_method="invalid")


@patch("github_mcp.tools.pull_requests.github")
class TestListPRFiles:
    async def test_returns_changed_files(self, mock_github):
        mock_github.get = AsyncMock(
            return_value=[
                {
                    "filename": "src/main.py",
                    "status": "modified",
                    "additions": 10,
                    "deletions": 2,
                    "changes": 12,
                    "patch": "@@ -1,5 +1,13 @@\n+new code",
                }
            ]
        )
        result = json.loads(await list_pr_files("octocat", "Hello-World", 10))
        assert len(result) == 1
        assert result[0]["filename"] == "src/main.py"
        assert result[0]["status"] == "modified"


@patch("github_mcp.tools.pull_requests.github")
class TestListPRCommits:
    async def test_returns_commits(self, mock_github):
        mock_github.get = AsyncMock(
            return_value=[
                {
                    "sha": "abc1234567890",
                    "commit": {
                        "message": "Fix bug",
                        "author": {"name": "Dev", "date": "2024-01-01T00:00:00Z"},
                    },
                }
            ]
        )
        result = json.loads(await list_pr_commits("octocat", "Hello-World", 10))
        assert len(result) == 1
        assert result[0]["sha"] == "abc1234"
        assert result[0]["message"] == "Fix bug"


@patch("github_mcp.tools.pull_requests.github")
class TestUpdatePullRequestBranch:
    async def test_updates_branch(self, mock_github):
        mock_github.put = AsyncMock(
            return_value={
                "message": "Updating pull request branch.",
                "url": "https://github.com/octocat/Hello-World/pull/10",
            }
        )
        result = json.loads(await update_pull_request_branch("octocat", "Hello-World", 10))
        assert result["message"] == "Updating pull request branch."
        mock_github.put.assert_called_once_with(
            "/repos/octocat/Hello-World/pulls/10/update-branch",
            json={},
        )

    async def test_sends_expected_head_sha(self, mock_github):
        mock_github.put = AsyncMock(
            return_value={"message": "Updating pull request branch.", "url": "https://example.com"}
        )
        await update_pull_request_branch("octocat", "Hello-World", 10, expected_head_sha="abc123")
        payload = mock_github.put.call_args[1]["json"]
        assert payload["expected_head_sha"] == "abc123"
