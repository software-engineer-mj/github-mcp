"""Tests for MCP server initialization and tool registration."""

import pytest

import github_mcp
import github_mcp.tools.actions
import github_mcp.tools.branch_protection
import github_mcp.tools.branches
import github_mcp.tools.collaborators
import github_mcp.tools.commit_statuses
import github_mcp.tools.discussions
import github_mcp.tools.files
import github_mcp.tools.gists
import github_mcp.tools.git
import github_mcp.tools.issues
import github_mcp.tools.labels
import github_mcp.tools.notifications
import github_mcp.tools.organizations
import github_mcp.tools.projects
import github_mcp.tools.projects_v2
import github_mcp.tools.pull_requests
import github_mcp.tools.releases
import github_mcp.tools.repositories
import github_mcp.tools.review_comments
import github_mcp.tools.reviews
import github_mcp.tools.search
import github_mcp.tools.stars
import github_mcp.tools.tags
import github_mcp.tools.users
import github_mcp.tools.webhooks


async def _get_tool_names() -> set[str]:
    tools = await github_mcp.mcp.list_tools()
    return {t.name for t in tools}


@pytest.mark.asyncio
class TestServerInitialization:
    def test_mcp_instance_exists(self):
        assert github_mcp.mcp is not None
        assert github_mcp.mcp.name == "github"

    async def test_total_tool_count(self):
        tools = await _get_tool_names()
        assert len(tools) == 87

    async def test_repository_tools_registered(self):
        tools = await _get_tool_names()
        expected = {
            "list_repositories",
            "get_repository",
            "create_repository",
            "fork_repository",
            "list_commits",
            "get_file_contents",
        }
        assert expected.issubset(tools)

    async def test_issue_tools_registered(self):
        tools = await _get_tool_names()
        expected = {
            "list_issues",
            "get_issue",
            "create_issue",
            "update_issue",
            "list_issue_comments",
            "create_issue_comment",
        }
        assert expected.issubset(tools)

    async def test_pull_request_tools_registered(self):
        tools = await _get_tool_names()
        expected = {
            "list_pull_requests",
            "get_pull_request",
            "create_pull_request",
            "update_pull_request",
            "merge_pull_request",
            "list_pr_files",
            "list_pr_commits",
        }
        assert expected.issubset(tools)

    async def test_search_tools_registered(self):
        tools = await _get_tool_names()
        expected = {
            "search_repositories",
            "search_code",
            "search_issues",
            "search_users",
        }
        assert expected.issubset(tools)

    async def test_actions_tools_registered(self):
        tools = await _get_tool_names()
        expected = {
            "list_workflows",
            "list_workflow_runs",
            "trigger_workflow",
            "cancel_workflow_run",
        }
        assert expected.issubset(tools)

    async def test_release_tools_registered(self):
        tools = await _get_tool_names()
        expected = {"list_releases", "get_latest_release", "create_release"}
        assert expected.issubset(tools)

    async def test_organization_tools_registered(self):
        tools = await _get_tool_names()
        expected = {"list_user_orgs", "get_organization", "list_org_members"}
        assert expected.issubset(tools)

    async def test_branch_tools_registered(self):
        tools = await _get_tool_names()
        expected = {"list_branches", "create_branch", "delete_branch"}
        assert expected.issubset(tools)

    async def test_webhook_tools_registered(self):
        tools = await _get_tool_names()
        expected = {"list_webhooks", "create_webhook", "delete_webhook"}
        assert expected.issubset(tools)

    async def test_file_tools_registered(self):
        tools = await _get_tool_names()
        expected = {"create_or_update_file", "delete_file"}
        assert expected.issubset(tools)

    async def test_review_tools_registered(self):
        tools = await _get_tool_names()
        expected = {"create_pr_review", "list_pr_reviews"}
        assert expected.issubset(tools)

    async def test_label_tools_registered(self):
        tools = await _get_tool_names()
        expected = {"list_labels", "create_label", "delete_label"}
        assert expected.issubset(tools)

    async def test_gist_tools_registered(self):
        tools = await _get_tool_names()
        expected = {"list_gists", "get_gist", "create_gist"}
        assert expected.issubset(tools)

    async def test_star_tools_registered(self):
        tools = await _get_tool_names()
        expected = {"list_starred_repos", "star_repository", "unstar_repository"}
        assert expected.issubset(tools)

    async def test_user_tools_registered(self):
        tools = await _get_tool_names()
        expected = {"get_authenticated_user", "get_user"}
        assert expected.issubset(tools)

    async def test_notification_tools_registered(self):
        tools = await _get_tool_names()
        expected = {"list_notifications", "mark_notifications_read", "mark_thread_read"}
        assert expected.issubset(tools)

    async def test_collaborator_tools_registered(self):
        tools = await _get_tool_names()
        expected = {"list_collaborators", "add_collaborator", "remove_collaborator"}
        assert expected.issubset(tools)

    async def test_project_tools_registered(self):
        tools = await _get_tool_names()
        expected = {"list_repo_projects", "list_org_projects"}
        assert expected.issubset(tools)

    async def test_branch_protection_tools_registered(self):
        tools = await _get_tool_names()
        expected = {"get_branch_protection", "update_branch_protection", "delete_branch_protection"}
        assert expected.issubset(tools)

    async def test_commit_status_tools_registered(self):
        tools = await _get_tool_names()
        expected = {"list_commit_statuses", "create_commit_status", "list_check_runs", "get_check_run"}
        assert expected.issubset(tools)

    async def test_review_comment_tools_registered(self):
        tools = await _get_tool_names()
        expected = {"list_review_comments", "create_review_comment", "reply_to_review_comment"}
        assert expected.issubset(tools)

    async def test_tag_tools_registered(self):
        tools = await _get_tool_names()
        expected = {"list_tags", "get_tag"}
        assert expected.issubset(tools)

    async def test_git_tools_registered(self):
        tools = await _get_tool_names()
        expected = {"get_repository_tree", "push_files"}
        assert expected.issubset(tools)

    async def test_discussion_tools_registered(self):
        tools = await _get_tool_names()
        expected = {"list_discussions", "get_discussion", "get_discussion_comments", "list_discussion_categories"}
        assert expected.issubset(tools)

    async def test_projects_v2_tools_registered(self):
        tools = await _get_tool_names()
        expected = {"list_projects_v2", "get_project_v2", "list_project_v2_items"}
        assert expected.issubset(tools)

    async def test_new_rest_tools_registered(self):
        tools = await _get_tool_names()
        expected = {"get_release_by_tag", "update_pull_request_branch", "get_commit", "update_gist"}
        assert expected.issubset(tools)
