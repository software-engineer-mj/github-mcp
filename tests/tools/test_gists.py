"""Tests for gist tools."""

import json
from unittest.mock import AsyncMock, patch

from github_mcp.tools.gists import (
    create_gist,
    get_gist,
    list_gists,
    update_gist,
)


@patch("github_mcp.tools.gists.github")
class TestListGists:
    async def test_returns_authenticated_user_gists(self, mock_github):
        mock_github.get = AsyncMock(
            return_value=[
                {
                    "id": "abc123",
                    "description": "Hello World gist",
                    "public": True,
                    "files": {"hello.py": {}},
                    "comments": 0,
                    "created_at": "2024-01-01T00:00:00Z",
                    "updated_at": "2024-01-01T00:00:00Z",
                    "html_url": "https://gist.github.com/abc123",
                }
            ]
        )
        result = json.loads(await list_gists())
        assert len(result) == 1
        assert result[0]["files"] == ["hello.py"]
        mock_github.get.assert_called_once_with("/gists", params={"per_page": 20, "page": 1})

    async def test_returns_user_gists(self, mock_github):
        mock_github.get = AsyncMock(return_value=[])
        await list_gists(username="octocat")
        call_path = mock_github.get.call_args[0][0]
        assert call_path == "/users/octocat/gists"


@patch("github_mcp.tools.gists.github")
class TestGetGist:
    async def test_returns_gist_with_content(self, mock_github):
        mock_github.get = AsyncMock(
            return_value={
                "id": "abc123",
                "description": "Test gist",
                "public": True,
                "owner": {"login": "octocat"},
                "files": {
                    "hello.py": {
                        "filename": "hello.py",
                        "language": "Python",
                        "size": 22,
                        "content": "print('hello world')",
                    }
                },
                "comments": 0,
                "created_at": "2024-01-01T00:00:00Z",
                "updated_at": "2024-01-01T00:00:00Z",
                "html_url": "https://gist.github.com/abc123",
            }
        )
        result = json.loads(await get_gist("abc123"))
        assert result["id"] == "abc123"
        assert result["files"]["hello.py"]["content"] == "print('hello world')"


@patch("github_mcp.tools.gists.github")
class TestCreateGist:
    async def test_creates_gist(self, mock_github):
        mock_github.post = AsyncMock(
            return_value={
                "id": "new123",
                "html_url": "https://gist.github.com/new123",
                "files": {"test.py": {}},
                "public": False,
            }
        )
        result = json.loads(
            await create_gist(
                files={"test.py": "print('test')"},
                description="Test gist",
            )
        )
        assert result["id"] == "new123"
        payload = mock_github.post.call_args[1]["json"]
        assert payload["files"]["test.py"]["content"] == "print('test')"
        assert payload["public"] is False


@patch("github_mcp.tools.gists.github")
class TestUpdateGist:
    async def test_updates_description(self, mock_github):
        mock_github.patch = AsyncMock(
            return_value={
                "id": "abc123",
                "html_url": "https://gist.github.com/abc123",
                "description": "Updated description",
                "files": {"hello.py": {}},
                "updated_at": "2024-02-01T00:00:00Z",
            }
        )
        result = json.loads(await update_gist("abc123", description="Updated description"))
        assert result["description"] == "Updated description"
        payload = mock_github.patch.call_args[1]["json"]
        assert payload["description"] == "Updated description"
        assert "files" not in payload

    async def test_updates_files(self, mock_github):
        mock_github.patch = AsyncMock(
            return_value={
                "id": "abc123",
                "html_url": "https://gist.github.com/abc123",
                "description": "",
                "files": {"new.py": {}},
                "updated_at": "2024-02-01T00:00:00Z",
            }
        )
        result = json.loads(await update_gist("abc123", files={"new.py": "print('new')"}))
        assert "new.py" in result["files"]
        payload = mock_github.patch.call_args[1]["json"]
        assert payload["files"]["new.py"]["content"] == "print('new')"

    async def test_deletes_file_with_empty_string(self, mock_github):
        mock_github.patch = AsyncMock(
            return_value={
                "id": "abc123",
                "html_url": "https://gist.github.com/abc123",
                "description": "",
                "files": {},
                "updated_at": "2024-02-01T00:00:00Z",
            }
        )
        await update_gist("abc123", files={"old.py": ""})
        payload = mock_github.patch.call_args[1]["json"]
        assert payload["files"]["old.py"] is None
