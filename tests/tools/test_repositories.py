"""Tests for repository tools."""

import base64
import json
from unittest.mock import AsyncMock, patch

import pytest

from github_mcp.exceptions import GitHubMCPError
from github_mcp.tools.repositories import (
    create_repository,
    fork_repository,
    get_commit,
    get_file_contents,
    get_repository,
    list_commits,
    list_repositories,
)

SAMPLE_REPO = {
    "full_name": "octocat/Hello-World",
    "description": "My first repository",
    "language": "Python",
    "stargazers_count": 100,
    "forks_count": 50,
    "private": False,
    "updated_at": "2024-01-01T00:00:00Z",
    "html_url": "https://github.com/octocat/Hello-World",
    "open_issues_count": 5,
    "watchers_count": 80,
    "default_branch": "main",
    "created_at": "2020-01-01T00:00:00Z",
    "clone_url": "https://github.com/octocat/Hello-World.git",
    "topics": ["python", "mcp"],
    "license": {"spdx_id": "MIT"},
}


@patch("github_mcp.tools.repositories.github")
class TestListRepositories:
    async def test_returns_formatted_repo_list(self, mock_github):
        mock_github.get = AsyncMock(return_value=[SAMPLE_REPO])
        result = json.loads(await list_repositories("octocat"))
        assert len(result) == 1
        assert result[0]["full_name"] == "octocat/Hello-World"
        assert result[0]["stars"] == 100

    async def test_passes_params_correctly(self, mock_github):
        mock_github.get = AsyncMock(return_value=[])
        await list_repositories("octocat", type="owner", sort="created", per_page=10, page=2)
        mock_github.get.assert_called_once_with(
            "/users/octocat/repos",
            params={"type": "owner", "sort": "created", "per_page": 10, "page": 2},
        )

    async def test_empty_list(self, mock_github):
        mock_github.get = AsyncMock(return_value=[])
        result = json.loads(await list_repositories("nobody"))
        assert result == []

    async def test_validates_type_enum(self, mock_github):
        with pytest.raises(GitHubMCPError, match="Invalid type"):
            await list_repositories("octocat", type="invalid")

    async def test_validates_sort_enum(self, mock_github):
        with pytest.raises(GitHubMCPError, match="Invalid sort"):
            await list_repositories("octocat", sort="invalid")

    async def test_clamps_per_page(self, mock_github):
        mock_github.get = AsyncMock(return_value=[])
        await list_repositories("octocat", per_page=200)
        call_params = mock_github.get.call_args[1]["params"]
        assert call_params["per_page"] == 100


@patch("github_mcp.tools.repositories.github")
class TestGetRepository:
    async def test_returns_repo_details(self, mock_github):
        mock_github.get = AsyncMock(return_value=SAMPLE_REPO)
        result = json.loads(await get_repository("octocat", "Hello-World"))
        assert result["full_name"] == "octocat/Hello-World"
        assert result["default_branch"] == "main"
        assert result["license"] == "MIT"
        assert result["topics"] == ["python", "mcp"]

    async def test_uses_cached_endpoint(self, mock_github):
        mock_github.get = AsyncMock(return_value=SAMPLE_REPO)
        await get_repository("octocat", "Hello-World")
        mock_github.get.assert_called_once_with("/repos/octocat/Hello-World")


@patch("github_mcp.tools.repositories.github")
class TestCreateRepository:
    async def test_creates_repo_successfully(self, mock_github):
        mock_github.post = AsyncMock(
            return_value={
                "full_name": "octocat/new-repo",
                "html_url": "https://github.com/octocat/new-repo",
                "clone_url": "https://github.com/octocat/new-repo.git",
                "private": False,
            }
        )
        result = json.loads(await create_repository("new-repo", description="A test repo"))
        assert result["full_name"] == "octocat/new-repo"
        mock_github.post.assert_called_once_with(
            "/user/repos",
            json={
                "name": "new-repo",
                "description": "A test repo",
                "private": False,
                "auto_init": True,
            },
        )

    async def test_creates_private_repo(self, mock_github):
        mock_github.post = AsyncMock(
            return_value={
                "full_name": "octocat/secret",
                "html_url": "https://github.com/octocat/secret",
                "clone_url": "https://github.com/octocat/secret.git",
                "private": True,
            }
        )
        result = json.loads(await create_repository("secret", private=True))
        assert result["private"] is True


@patch("github_mcp.tools.repositories.github")
class TestForkRepository:
    async def test_forks_repo(self, mock_github):
        mock_github.post = AsyncMock(
            return_value={
                "full_name": "user/Hello-World",
                "html_url": "https://github.com/user/Hello-World",
                "clone_url": "https://github.com/user/Hello-World.git",
            }
        )
        result = json.loads(await fork_repository("octocat", "Hello-World"))
        assert result["full_name"] == "user/Hello-World"

    async def test_forks_to_org(self, mock_github):
        mock_github.post = AsyncMock(
            return_value={
                "full_name": "myorg/Hello-World",
                "html_url": "https://github.com/myorg/Hello-World",
                "clone_url": "https://github.com/myorg/Hello-World.git",
            }
        )
        await fork_repository("octocat", "Hello-World", organization="myorg")
        mock_github.post.assert_called_once_with(
            "/repos/octocat/Hello-World/forks",
            json={"organization": "myorg"},
        )


@patch("github_mcp.tools.repositories.github")
class TestListCommits:
    async def test_returns_commit_list(self, mock_github):
        mock_github.get = AsyncMock(
            return_value=[
                {
                    "sha": "abc1234567890",
                    "commit": {
                        "message": "Initial commit\n\nMore details",
                        "author": {"name": "Octocat", "date": "2024-01-01T00:00:00Z"},
                    },
                    "html_url": "https://github.com/octocat/Hello-World/commit/abc1234",
                }
            ]
        )
        result = json.loads(await list_commits("octocat", "Hello-World"))
        assert len(result) == 1
        assert result[0]["sha"] == "abc1234"  # truncated to 7 chars
        assert result[0]["message"] == "Initial commit"  # first line only

    async def test_passes_filter_params(self, mock_github):
        mock_github.get = AsyncMock(return_value=[])
        await list_commits(
            "octocat", "Hello-World", sha="main", author="octocat", since="2024-01-01", until="2024-12-31"
        )
        call_params = mock_github.get.call_args[1]["params"]
        assert call_params["sha"] == "main"
        assert call_params["author"] == "octocat"
        assert call_params["since"] == "2024-01-01"
        assert call_params["until"] == "2024-12-31"


@patch("github_mcp.tools.repositories.github")
class TestGetFileContents:
    async def test_returns_decoded_file_content_as_json(self, mock_github):
        content = base64.b64encode(b"print('hello')").decode()
        mock_github.get = AsyncMock(
            return_value={
                "name": "main.py",
                "path": "main.py",
                "encoding": "base64",
                "content": content,
                "size": 14,
                "html_url": "https://github.com/octocat/Hello-World/blob/main/main.py",
            }
        )
        result = json.loads(await get_file_contents("octocat", "Hello-World", "main.py"))
        assert result["type"] == "file"
        assert result["content"] == "print('hello')"

    async def test_returns_directory_listing_as_json(self, mock_github):
        mock_github.get = AsyncMock(
            return_value=[
                {"name": "README.md", "type": "file", "path": "README.md"},
                {"name": "src", "type": "dir", "path": "src"},
            ]
        )
        result = json.loads(await get_file_contents("octocat", "Hello-World", ""))
        assert result["type"] == "directory"
        assert len(result["entries"]) == 2
        assert result["entries"][0]["name"] == "README.md"
        assert result["entries"][1]["type"] == "dir"

    async def test_passes_ref_param(self, mock_github):
        content = base64.b64encode(b"v2").decode()
        mock_github.get = AsyncMock(
            return_value={
                "name": "file.txt",
                "path": "file.txt",
                "encoding": "base64",
                "content": content,
                "size": 2,
                "html_url": "https://example.com",
            }
        )
        await get_file_contents("octocat", "Hello-World", "file.txt", ref="develop")
        mock_github.get.assert_called_once_with(
            "/repos/octocat/Hello-World/contents/file.txt",
            params={"ref": "develop"},
        )

    async def test_handles_file_without_content(self, mock_github):
        mock_github.get = AsyncMock(
            return_value={
                "name": "large.bin",
                "size": 10000000,
                "html_url": "https://example.com",
            }
        )
        result = json.loads(await get_file_contents("octocat", "Hello-World", "large.bin"))
        assert result["type"] == "file"
        assert result["content"] is None


@patch("github_mcp.tools.repositories.github")
class TestGetCommit:
    async def test_returns_commit_details_with_stats(self, mock_github):
        mock_github.get = AsyncMock(
            return_value={
                "sha": "abc1234567890",
                "commit": {
                    "message": "Fix bug\n\nDetailed description",
                    "author": {"name": "Octocat", "email": "octocat@github.com", "date": "2024-01-01T00:00:00Z"},
                    "committer": {"name": "Octocat", "date": "2024-01-01T00:00:00Z"},
                },
                "stats": {"additions": 10, "deletions": 5, "total": 15},
                "files": [
                    {
                        "filename": "src/main.py",
                        "status": "modified",
                        "additions": 10,
                        "deletions": 5,
                        "changes": 15,
                        "patch": "@@ -1,5 +1,10 @@\n+new code",
                    }
                ],
                "html_url": "https://github.com/octocat/Hello-World/commit/abc1234",
                "parents": [{"sha": "def5678901234"}],
            }
        )
        result = json.loads(await get_commit("octocat", "Hello-World", "abc1234"))
        assert result["sha"] == "abc1234567890"
        assert result["message"] == "Fix bug\n\nDetailed description"
        assert result["stats"]["additions"] == 10
        assert len(result["files"]) == 1
        assert result["files"][0]["filename"] == "src/main.py"
        assert result["parents"] == ["def5678"]
        mock_github.get.assert_called_once_with("/repos/octocat/Hello-World/commits/abc1234")
