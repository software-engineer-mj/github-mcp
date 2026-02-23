"""Tests for discussion tools."""

import json
from unittest.mock import AsyncMock, patch

from github_mcp.tools.discussions import (
    get_discussion,
    get_discussion_comments,
    list_discussion_categories,
    list_discussions,
)


@patch("github_mcp.tools.discussions.github")
class TestListDiscussions:
    async def test_returns_discussions(self, mock_github):
        mock_github.graphql = AsyncMock(
            return_value={
                "repository": {
                    "discussions": {
                        "nodes": [
                            {
                                "number": 1,
                                "title": "Question about API",
                                "author": {"login": "octocat"},
                                "category": {"name": "Q&A"},
                                "createdAt": "2024-01-01T00:00:00Z",
                                "updatedAt": "2024-01-02T00:00:00Z",
                                "upvoteCount": 5,
                                "comments": {"totalCount": 3},
                                "url": "https://github.com/octocat/Hello-World/discussions/1",
                            }
                        ]
                    }
                }
            }
        )
        result = json.loads(await list_discussions("octocat", "Hello-World"))
        assert len(result) == 1
        assert result[0]["number"] == 1
        assert result[0]["title"] == "Question about API"
        assert result[0]["upvotes"] == 5
        assert result[0]["comments_count"] == 3

    async def test_clamps_first_parameter(self, mock_github):
        mock_github.graphql = AsyncMock(return_value={"repository": {"discussions": {"nodes": []}}})
        await list_discussions("octocat", "Hello-World", first=200)
        call_vars = mock_github.graphql.call_args[1]["variables"]
        assert call_vars["first"] == 100

    async def test_passes_category_id(self, mock_github):
        mock_github.graphql = AsyncMock(return_value={"repository": {"discussions": {"nodes": []}}})
        await list_discussions("octocat", "Hello-World", category_id="DIC_abc")
        call_vars = mock_github.graphql.call_args[1]["variables"]
        assert call_vars["categoryId"] == "DIC_abc"


@patch("github_mcp.tools.discussions.github")
class TestGetDiscussion:
    async def test_returns_discussion_details(self, mock_github):
        mock_github.graphql = AsyncMock(
            return_value={
                "repository": {
                    "discussion": {
                        "number": 1,
                        "title": "Question",
                        "body": "How do I...?",
                        "author": {"login": "octocat"},
                        "category": {"name": "Q&A"},
                        "createdAt": "2024-01-01T00:00:00Z",
                        "updatedAt": "2024-01-02T00:00:00Z",
                        "upvoteCount": 5,
                        "comments": {"totalCount": 3},
                        "labels": {"nodes": [{"name": "help wanted"}]},
                        "url": "https://github.com/octocat/Hello-World/discussions/1",
                    }
                }
            }
        )
        result = json.loads(await get_discussion("octocat", "Hello-World", 1))
        assert result["body"] == "How do I...?"
        assert result["labels"] == ["help wanted"]
        assert result["upvotes"] == 5


@patch("github_mcp.tools.discussions.github")
class TestGetDiscussionComments:
    async def test_returns_comments_with_replies(self, mock_github):
        mock_github.graphql = AsyncMock(
            return_value={
                "repository": {
                    "discussion": {
                        "comments": {
                            "nodes": [
                                {
                                    "id": "DC_123",
                                    "body": "Try this approach",
                                    "author": {"login": "helper"},
                                    "createdAt": "2024-01-01T00:00:00Z",
                                    "updatedAt": "2024-01-01T00:00:00Z",
                                    "upvoteCount": 2,
                                    "replies": {
                                        "nodes": [
                                            {
                                                "body": "That worked!",
                                                "author": {"login": "octocat"},
                                                "createdAt": "2024-01-02T00:00:00Z",
                                            }
                                        ]
                                    },
                                }
                            ]
                        }
                    }
                }
            }
        )
        result = json.loads(await get_discussion_comments("octocat", "Hello-World", 1))
        assert len(result) == 1
        assert result[0]["body"] == "Try this approach"
        assert len(result[0]["replies"]) == 1
        assert result[0]["replies"][0]["author"] == "octocat"

    async def test_clamps_first_parameter(self, mock_github):
        mock_github.graphql = AsyncMock(return_value={"repository": {"discussion": {"comments": {"nodes": []}}}})
        await get_discussion_comments("octocat", "Hello-World", 1, first=200)
        call_vars = mock_github.graphql.call_args[1]["variables"]
        assert call_vars["first"] == 100


@patch("github_mcp.tools.discussions.github")
class TestListDiscussionCategories:
    async def test_returns_categories(self, mock_github):
        mock_github.graphql = AsyncMock(
            return_value={
                "repository": {
                    "discussionCategories": {
                        "nodes": [
                            {
                                "id": "DIC_abc",
                                "name": "Q&A",
                                "description": "Ask questions",
                                "emoji": ":question:",
                                "isAnswerable": True,
                            }
                        ]
                    }
                }
            }
        )
        result = json.loads(await list_discussion_categories("octocat", "Hello-World"))
        assert len(result) == 1
        assert result[0]["name"] == "Q&A"
        assert result[0]["is_answerable"] is True
