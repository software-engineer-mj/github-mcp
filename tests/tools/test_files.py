"""Tests for file tools."""

import json
from unittest.mock import AsyncMock, patch

from github_mcp.tools.files import (
    create_or_update_file,
    delete_file,
)


@patch("github_mcp.tools.files.github")
class TestCreateOrUpdateFile:
    async def test_creates_new_file(self, mock_github):
        mock_github.put = AsyncMock(
            return_value={
                "content": {
                    "path": "hello.txt",
                    "sha": "abc123",
                    "html_url": "https://github.com/octocat/Hello-World/blob/main/hello.txt",
                },
                "commit": {
                    "sha": "def456789",
                    "message": "Create hello.txt",
                },
            }
        )
        result = json.loads(
            await create_or_update_file(
                "octocat",
                "Hello-World",
                "hello.txt",
                content="Hello World",
                message="Create hello.txt",
            )
        )
        assert result["path"] == "hello.txt"
        assert result["commit_message"] == "Create hello.txt"
        # Verify content was base64 encoded
        payload = mock_github.put.call_args[1]["json"]
        import base64

        decoded = base64.b64decode(payload["content"]).decode()
        assert decoded == "Hello World"

    async def test_updates_existing_file(self, mock_github):
        mock_github.put = AsyncMock(
            return_value={
                "content": {
                    "path": "hello.txt",
                    "sha": "newsha",
                    "html_url": "https://example.com",
                },
                "commit": {"sha": "commitsha", "message": "Update"},
            }
        )
        await create_or_update_file(
            "octocat",
            "Hello-World",
            "hello.txt",
            content="Updated",
            message="Update",
            sha="oldsha",
        )
        payload = mock_github.put.call_args[1]["json"]
        assert payload["sha"] == "oldsha"

    async def test_specifies_branch(self, mock_github):
        mock_github.put = AsyncMock(
            return_value={
                "content": {"path": "f.txt", "sha": "s", "html_url": "u"},
                "commit": {"sha": "c", "message": "m"},
            }
        )
        await create_or_update_file(
            "octocat",
            "Hello-World",
            "f.txt",
            content="data",
            message="msg",
            branch="develop",
        )
        payload = mock_github.put.call_args[1]["json"]
        assert payload["branch"] == "develop"


@patch("github_mcp.tools.files.github")
class TestDeleteFile:
    async def test_deletes_file(self, mock_github):
        mock_github.delete_with_body = AsyncMock(
            return_value={
                "commit": {"sha": "abc1234567890"},
            }
        )
        result = json.loads(
            await delete_file(
                "octocat",
                "Hello-World",
                "old.txt",
                message="Remove old file",
                sha="filesha123",
            )
        )
        assert result["path"] == "old.txt"
        assert result["status"] == "deleted"
        mock_github.delete_with_body.assert_called_once()
