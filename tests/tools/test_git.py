"""Tests for Git Data API tools."""

import json
from unittest.mock import AsyncMock, patch

from github_mcp.tools.git import get_repository_tree, push_files


@patch("github_mcp.tools.git.github")
class TestGetRepositoryTree:
    async def test_returns_tree(self, mock_github):
        mock_github.get = AsyncMock(
            return_value={
                "sha": "abc123",
                "truncated": False,
                "tree": [
                    {"path": "README.md", "mode": "100644", "type": "blob", "sha": "def456", "size": 100},
                    {"path": "src", "mode": "040000", "type": "tree", "sha": "ghi789", "size": None},
                ],
            }
        )
        result = json.loads(await get_repository_tree("octocat", "Hello-World", "abc123"))
        assert result["sha"] == "abc123"
        assert result["truncated"] is False
        assert len(result["tree"]) == 2
        assert result["tree"][0]["path"] == "README.md"
        assert result["tree"][0]["type"] == "blob"

    async def test_recursive_flag(self, mock_github):
        mock_github.get = AsyncMock(return_value={"sha": "abc", "truncated": False, "tree": []})
        await get_repository_tree("octocat", "Hello-World", "abc", recursive=True)
        call_params = mock_github.get.call_args[1]["params"]
        assert call_params["recursive"] == "1"

    async def test_non_recursive_no_param(self, mock_github):
        mock_github.get = AsyncMock(return_value={"sha": "abc", "truncated": False, "tree": []})
        await get_repository_tree("octocat", "Hello-World", "abc")
        call_params = mock_github.get.call_args[1].get("params", {})
        assert "recursive" not in call_params


@patch("github_mcp.tools.git.github")
class TestPushFiles:
    async def test_pushes_single_file(self, mock_github):
        mock_github.get = AsyncMock(
            side_effect=[
                {"object": {"sha": "head123"}},
                {"tree": {"sha": "basetree456"}},
            ]
        )
        mock_github.post = AsyncMock(
            side_effect=[
                {"sha": "blob789"},
                {"sha": "newtree012"},
                {"sha": "newcommit345"},
            ]
        )
        mock_github.patch = AsyncMock(return_value={"object": {"sha": "newcommit345"}})

        result = json.loads(
            await push_files("octocat", "Hello-World", "main", {"test.py": "print('test')"}, "Add test file")
        )
        assert result["commit_sha"] == "newcomm"
        assert result["branch"] == "main"
        assert result["files_pushed"] == ["test.py"]
        assert result["message"] == "Add test file"

        mock_github.patch.assert_called_once_with(
            "/repos/octocat/Hello-World/git/refs/heads/main",
            json={"sha": "newcommit345"},
        )

    async def test_pushes_multiple_files(self, mock_github):
        mock_github.get = AsyncMock(
            side_effect=[
                {"object": {"sha": "head123"}},
                {"tree": {"sha": "basetree456"}},
            ]
        )
        mock_github.post = AsyncMock(
            side_effect=[
                {"sha": "blob1"},
                {"sha": "blob2"},
                {"sha": "newtree"},
                {"sha": "newcomm"},
            ]
        )
        mock_github.patch = AsyncMock(return_value={"object": {"sha": "newcomm"}})

        result = json.loads(
            await push_files(
                "octocat",
                "Hello-World",
                "main",
                {"a.py": "aaa", "b.py": "bbb"},
                "Add two files",
            )
        )
        assert len(result["files_pushed"]) == 2
        tree_call = mock_github.post.call_args_list[2]
        tree_payload = tree_call[1]["json"]
        assert len(tree_payload["tree"]) == 2
        assert tree_payload["base_tree"] == "basetree456"
