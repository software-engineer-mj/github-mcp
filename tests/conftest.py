"""Shared test fixtures for the GitHub MCP server test suite."""

from unittest.mock import AsyncMock, patch

import pytest


@pytest.fixture
def mock_github():
    """Patch the global github client with AsyncMock methods.

    Yields a mock object whose .get, .get_all, .post,
    .patch, .put, .delete, and .delete_with_body are all AsyncMocks
    that can be configured per-test with return_value or side_effect.
    """
    with patch("github_mcp.client.github") as mock:
        mock.get = AsyncMock()
        mock.get_all = AsyncMock()
        mock.post = AsyncMock()
        mock.patch = AsyncMock()
        mock.put = AsyncMock()
        mock.delete = AsyncMock()
        mock.delete_with_body = AsyncMock()
        mock.graphql = AsyncMock()
        yield mock
