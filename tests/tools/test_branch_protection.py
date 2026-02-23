"""Tests for branch protection tools."""

import json
from unittest.mock import AsyncMock, patch

from github_mcp.tools.branch_protection import (
    delete_branch_protection,
    get_branch_protection,
    update_branch_protection,
)


SAMPLE_PROTECTION = {
    "required_status_checks": {
        "strict": True,
        "contexts": ["ci/tests", "ci/lint"],
    },
    "required_pull_request_reviews": {
        "dismiss_stale_reviews": True,
        "require_code_owner_reviews": True,
        "required_approving_review_count": 2,
        "require_last_push_approval": False,
    },
    "enforce_admins": {"enabled": True},
    "required_linear_history": {"enabled": False},
    "allow_force_pushes": {"enabled": False},
    "allow_deletions": {"enabled": False},
    "block_creations": {"enabled": False},
    "required_conversation_resolution": {"enabled": True},
    "required_signatures": {"enabled": False},
    "lock_branch": {"enabled": False},
}


@patch("github_mcp.tools.branch_protection.github")
class TestGetBranchProtection:
    async def test_returns_protection_rules(self, mock_github):
        mock_github.get = AsyncMock(return_value=SAMPLE_PROTECTION)
        result = json.loads(await get_branch_protection("octocat", "Hello-World", "main"))
        assert result["branch"] == "main"
        assert result["required_status_checks"]["strict"] is True
        assert "ci/tests" in result["required_status_checks"]["contexts"]
        assert result["required_pull_request_reviews"]["required_approving_review_count"] == 2
        assert result["enforce_admins"] is True
        assert result["required_conversation_resolution"] is True
        mock_github.get.assert_called_once_with(
            "/repos/octocat/Hello-World/branches/main/protection"
        )

    async def test_handles_minimal_protection(self, mock_github):
        mock_github.get = AsyncMock(
            return_value={
                "enforce_admins": {"enabled": False},
                "required_linear_history": {"enabled": False},
                "allow_force_pushes": {"enabled": False},
                "allow_deletions": {"enabled": False},
            }
        )
        result = json.loads(await get_branch_protection("octocat", "Hello-World", "develop"))
        assert result["branch"] == "develop"
        assert "required_status_checks" not in result
        assert "required_pull_request_reviews" not in result


@patch("github_mcp.tools.branch_protection.github")
class TestUpdateBranchProtection:
    async def test_updates_with_status_checks_and_reviews(self, mock_github):
        mock_github.put = AsyncMock(return_value=SAMPLE_PROTECTION)
        result = json.loads(
            await update_branch_protection(
                owner="octocat",
                repo="Hello-World",
                branch="main",
                required_status_checks_strict=True,
                required_status_checks_contexts=["ci/tests", "ci/lint"],
                enforce_admins=True,
                required_approving_review_count=2,
                dismiss_stale_reviews=True,
                require_code_owner_reviews=True,
                required_conversation_resolution=True,
            )
        )
        assert result["status"] == "updated"
        assert result["branch"] == "main"
        payload = mock_github.put.call_args[1]["json"]
        assert payload["required_status_checks"]["strict"] is True
        assert payload["required_status_checks"]["contexts"] == ["ci/tests", "ci/lint"]
        assert payload["required_pull_request_reviews"]["required_approving_review_count"] == 2
        assert payload["enforce_admins"] is True

    async def test_updates_minimal_protection(self, mock_github):
        mock_github.put = AsyncMock(
            return_value={
                "enforce_admins": {"enabled": False},
                "required_linear_history": {"enabled": False},
                "allow_force_pushes": {"enabled": False},
                "allow_deletions": {"enabled": False},
            }
        )
        await update_branch_protection("octocat", "Hello-World", "main")
        payload = mock_github.put.call_args[1]["json"]
        assert payload["required_status_checks"] is None
        assert payload["required_pull_request_reviews"] is None
        assert payload["enforce_admins"] is False

    async def test_clamps_review_count(self, mock_github):
        mock_github.put = AsyncMock(return_value=SAMPLE_PROTECTION)
        await update_branch_protection(
            "octocat", "Hello-World", "main",
            required_approving_review_count=10,
        )
        payload = mock_github.put.call_args[1]["json"]
        assert payload["required_pull_request_reviews"]["required_approving_review_count"] == 6


@patch("github_mcp.tools.branch_protection.github")
class TestDeleteBranchProtection:
    async def test_deletes_protection(self, mock_github):
        mock_github.delete = AsyncMock(return_value={"status": "success"})
        result = json.loads(await delete_branch_protection("octocat", "Hello-World", "main"))
        assert result["branch"] == "main"
        assert result["status"] == "protection_deleted"
        mock_github.delete.assert_called_once_with(
            "/repos/octocat/Hello-World/branches/main/protection"
        )
