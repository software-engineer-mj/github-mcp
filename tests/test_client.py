"""Tests for the GitHub API HTTP client."""

import os
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest

from github_mcp.client import GitHubClient, _TokenAuth
from github_mcp.exceptions import (
    AuthenticationError,
    ForbiddenError,
    GitHubAPIError,
    NotFoundError,
    RateLimitError,
    ValidationError,
)


class TestTokenAuth:
    def test_adds_auth_header_when_token_set(self):
        with patch.dict(os.environ, {"GITHUB_TOKEN": "ghp_test123"}):
            auth = _TokenAuth()
            request = httpx.Request("GET", "https://api.github.com/user")
            flow = auth.auth_flow(request)
            modified = next(flow)
            assert modified.headers["Authorization"] == "Bearer ghp_test123"

    def test_no_auth_header_when_token_missing(self):
        with patch.dict(os.environ, {}, clear=True):
            auth = _TokenAuth()
            request = httpx.Request("GET", "https://api.github.com/user")
            flow = auth.auth_flow(request)
            modified = next(flow)
            assert "Authorization" not in modified.headers


class TestGetClient:
    async def test_creates_client_with_github_headers(self):
        client = GitHubClient()
        http_client = await client._get_client()
        assert http_client.headers["Accept"] == "application/vnd.github+json"
        assert http_client.headers["X-GitHub-Api-Version"] == "2022-11-28"
        assert "github-mcp-server" in http_client.headers["User-Agent"]
        await client.close()

    async def test_reuses_existing_client(self):
        client = GitHubClient()
        c1 = await client._get_client()
        c2 = await client._get_client()
        assert c1 is c2
        await client.close()


def _mock_response(status_code=200, json_data=None, headers=None):
    """Helper to build a properly configured mock response."""
    resp = MagicMock(spec=httpx.Response)
    resp.status_code = status_code
    resp.json.return_value = json_data or {}
    resp.text = str(json_data or {})
    resp.headers = headers or {}
    return resp


class TestGitHubClient:
    @pytest.fixture
    def client(self):
        c = GitHubClient()
        # Pre-set a mock httpx client so _get_client doesn't create a real one
        c._client = AsyncMock()
        c._client.is_closed = False
        return c

    async def test_get_sends_request(self, client):
        client._client.request.return_value = _mock_response(200, {"key": "value"})
        result = await client.get("/test")
        assert result == {"key": "value"}
        client._client.request.assert_called_once_with("GET", "/test", params=None, json=None)

    async def test_get_with_params(self, client):
        client._client.request.return_value = _mock_response(200, [])
        await client.get("/repos", params={"page": 1})
        client._client.request.assert_called_once_with("GET", "/repos", params={"page": 1}, json=None)

    async def test_post_sends_json_body(self, client):
        client._client.request.return_value = _mock_response(201, {"id": 1})
        result = await client.post("/repos", json={"name": "test"})
        assert result == {"id": 1}
        client._client.request.assert_called_once_with("POST", "/repos", params=None, json={"name": "test"})

    async def test_patch_sends_json_body(self, client):
        client._client.request.return_value = _mock_response(200, {"updated": True})
        result = await client.patch("/repos/owner/repo", json={"name": "new"})
        assert result == {"updated": True}

    async def test_put_sends_json_body(self, client):
        client._client.request.return_value = _mock_response(200, {"merged": True})
        result = await client.put("/merge", json={"method": "squash"})
        assert result == {"merged": True}

    async def test_delete_returns_success_on_204(self, client):
        client._client.request.return_value = _mock_response(204)
        result = await client.delete("/repos/owner/repo")
        assert result["status"] == "success"

    async def test_delete_with_body(self, client):
        client._client.request.return_value = _mock_response(200, {"commit": {"sha": "abc1234"}})
        result = await client.delete_with_body("/contents/file.txt", json={"sha": "abc"})
        assert result["commit"]["sha"] == "abc1234"
        client._client.request.assert_called_once_with("DELETE", "/contents/file.txt", params=None, json={"sha": "abc"})


class TestGitHubClientErrors:
    @pytest.fixture
    def client(self):
        c = GitHubClient()
        c._client = AsyncMock()
        c._client.is_closed = False
        return c

    async def test_raises_authentication_error_on_401(self, client):
        client._client.request.return_value = _mock_response(401, {"message": "Bad credentials"})
        with pytest.raises(AuthenticationError, match="Check your GITHUB_TOKEN"):
            await client.get("/user")

    async def test_raises_rate_limit_error_on_403_with_zero_remaining(self, client):
        client._client.request.return_value = _mock_response(
            403,
            {"message": "API rate limit exceeded"},
            headers={"x-ratelimit-remaining": "0"},
        )
        with pytest.raises(RateLimitError):
            await client.get("/search/code")

    async def test_raises_forbidden_error_on_403_with_remaining(self, client):
        client._client.request.return_value = _mock_response(
            403,
            {"message": "Resource not accessible by token"},
            headers={"x-ratelimit-remaining": "100"},
        )
        with pytest.raises(ForbiddenError, match="Insufficient permissions"):
            await client.get("/repos/private/repo")

    async def test_raises_not_found_error_on_404(self, client):
        client._client.request.return_value = _mock_response(404, {"message": "Not Found"})
        with pytest.raises(NotFoundError, match="Resource not found"):
            await client.get("/repos/owner/nonexistent")

    async def test_raises_validation_error_on_422(self, client):
        client._client.request.return_value = _mock_response(
            422,
            {"message": "Validation Failed", "errors": [{"field": "name", "code": "already_exists"}]},
        )
        with pytest.raises(ValidationError, match="Validation Failed"):
            await client.post("/user/repos", json={"name": "existing"})

    async def test_raises_generic_api_error_on_500(self, client):
        # 500 with all retries exhausted
        client._client.request.return_value = _mock_response(500, {"message": "Internal Server Error"})
        with pytest.raises(GitHubAPIError, match="500"):
            await client.get("/broken")

    async def test_raises_rate_limit_error_on_429(self, client):
        client._client.request.return_value = _mock_response(
            429,
            {"message": "Too many requests"},
            headers={"retry-after": "60"},
        )
        with pytest.raises(RateLimitError):
            await client.get("/search/code")


class TestGitHubClientRetry:
    @pytest.fixture
    def client(self):
        c = GitHubClient()
        c._client = AsyncMock()
        c._client.is_closed = False
        return c

    @patch("github_mcp.client.asyncio.sleep", new_callable=AsyncMock)
    async def test_retries_on_502_then_succeeds(self, mock_sleep, client):
        client._client.request.side_effect = [
            _mock_response(502, {"message": "Bad Gateway"}),
            _mock_response(200, {"ok": True}),
        ]
        result = await client.get("/test")
        assert result == {"ok": True}
        assert client._client.request.call_count == 2
        mock_sleep.assert_called_once()

    @patch("github_mcp.client.asyncio.sleep", new_callable=AsyncMock)
    async def test_retries_on_connection_error(self, mock_sleep, client):
        client._client.request.side_effect = [
            httpx.ConnectError("Connection refused"),
            _mock_response(200, {"recovered": True}),
        ]
        result = await client.get("/test")
        assert result == {"recovered": True}
        assert client._client.request.call_count == 2

    @patch("github_mcp.client.asyncio.sleep", new_callable=AsyncMock)
    async def test_retries_on_timeout(self, mock_sleep, client):
        client._client.request.side_effect = [
            httpx.TimeoutException("Timeout"),
            _mock_response(200, {"ok": True}),
        ]
        result = await client.get("/test")
        assert result == {"ok": True}

    @patch("github_mcp.client.asyncio.sleep", new_callable=AsyncMock)
    async def test_exhausts_retries_on_persistent_connection_error(self, mock_sleep, client):
        client._client.request.side_effect = httpx.ConnectError("Connection refused")
        with pytest.raises(httpx.ConnectError):
            await client.get("/test")
        assert client._client.request.call_count == 4  # 1 + 3 retries


class TestGitHubClientRateLimit:
    @pytest.fixture
    def client(self):
        c = GitHubClient()
        c._client = AsyncMock()
        c._client.is_closed = False
        return c

    async def test_tracks_rate_limit_from_headers(self, client):
        client._client.request.return_value = _mock_response(
            200,
            {"ok": True},
            headers={"x-ratelimit-remaining": "4999", "x-ratelimit-reset": "1700000000"},
        )
        await client.get("/test")
        assert client._rate_limit_remaining == 4999
        assert client._rate_limit_reset == 1700000000.0

    async def test_close_shuts_down_client(self, client):
        mock_httpx = client._client
        await client.close()
        mock_httpx.aclose.assert_called_once()
        assert client._client is None


class TestGraphQL:
    @pytest.fixture
    def client(self):
        c = GitHubClient()
        c._client = AsyncMock()
        c._client.is_closed = False
        return c

    async def test_sends_graphql_query(self, client):
        client._client.request.return_value = _mock_response(
            200, {"data": {"repository": {"name": "Hello-World"}}}
        )
        result = await client.graphql("query { repository(owner:\"o\", name:\"r\") { name } }")
        assert result == {"repository": {"name": "Hello-World"}}

    async def test_sends_variables(self, client):
        client._client.request.return_value = _mock_response(
            200, {"data": {"viewer": {"login": "octocat"}}}
        )
        await client.graphql(
            "query($login: String!) { user(login: $login) { name } }",
            variables={"login": "octocat"},
        )
        call_args = client._client.request.call_args
        assert call_args[1]["json"]["variables"] == {"login": "octocat"}

    async def test_raises_on_graphql_errors(self, client):
        client._client.request.return_value = _mock_response(
            200, {"errors": [{"message": "Field 'foo' doesn't exist"}]}
        )
        with pytest.raises(GitHubAPIError, match="GraphQL error"):
            await client.graphql("{ foo }")

    async def test_graphql_not_found_error(self, client):
        client._client.request.return_value = _mock_response(
            200, {"errors": [{"message": "Could not resolve to a Repository", "type": "NOT_FOUND"}]}
        )
        with pytest.raises(NotFoundError, match="GraphQL error"):
            await client.graphql("{ repository(owner: \"x\", name: \"y\") { id } }")

    async def test_graphql_auth_error(self, client):
        client._client.request.return_value = _mock_response(
            200, {"errors": [{"message": "Requires scopes", "type": "INSUFFICIENT_SCOPES"}]}
        )
        with pytest.raises(AuthenticationError, match="GraphQL error"):
            await client.graphql("{ viewer { login } }")

    async def test_graphql_forbidden_error(self, client):
        client._client.request.return_value = _mock_response(
            200, {"errors": [{"message": "Access denied", "type": "FORBIDDEN"}]}
        )
        with pytest.raises(ForbiddenError, match="GraphQL error"):
            await client.graphql("{ viewer { login } }")

    async def test_graphql_rate_limit_error(self, client):
        client._client.request.return_value = _mock_response(
            200, {"errors": [{"message": "Rate limit exceeded", "type": "RATE_LIMITED"}]}
        )
        with pytest.raises(RateLimitError, match="GraphQL error"):
            await client.graphql("{ viewer { login } }")

    async def test_returns_raw_result_without_data_key(self, client):
        client._client.request.return_value = _mock_response(200, {"something": "else"})
        result = await client.graphql("{ viewer { login } }")
        assert result == {"something": "else"}


class TestGetRetryDelay:
    def test_uses_retry_after_header(self):
        client = GitHubClient()
        resp = _mock_response(429, headers={"retry-after": "30"})
        assert client._get_retry_delay(resp, 0) == 30.0

    def test_exponential_backoff_without_header(self):
        client = GitHubClient()
        resp = _mock_response(502)
        assert client._get_retry_delay(resp, 0) == 1  # 2^0
        assert client._get_retry_delay(resp, 1) == 2  # 2^1
        assert client._get_retry_delay(resp, 2) == 4  # 2^2

    def test_backoff_capped_at_30(self):
        client = GitHubClient()
        assert client._get_retry_delay(None, 10) == 30  # 2^10 = 1024, capped at 30
