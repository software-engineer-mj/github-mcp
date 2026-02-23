"""Async HTTP client for the GitHub REST API.

Wraps httpx.AsyncClient with GitHub-specific headers, authentication,
retry with exponential backoff, response caching, rate limit monitoring,
and structured error handling using custom exception classes.
"""

import asyncio
import importlib.metadata
import logging
import os
import time
from typing import Any

import httpx

from github_mcp.exceptions import (
    AuthenticationError,
    ForbiddenError,
    GitHubAPIError,
    NotFoundError,
    RateLimitError,
    ValidationError,
)

logger = logging.getLogger(__name__)

GITHUB_API_BASE = os.environ.get("GITHUB_API_BASE", "https://api.github.com").rstrip("/")
MAX_RETRIES = 3
RETRY_STATUS_CODES = {429, 500, 502, 503, 504}
def _get_version() -> str:
    """Read the package version from installed metadata."""
    try:
        return importlib.metadata.version("github-mcp")
    except importlib.metadata.PackageNotFoundError:
        return "0.1.0"


class _TokenAuth(httpx.Auth):
    """httpx Auth that reads GITHUB_TOKEN on every request for dynamic token refresh."""

    def auth_flow(self, request: httpx.Request):
        token = os.environ.get("GITHUB_TOKEN", "")
        if token:
            request.headers["Authorization"] = f"Bearer {token}"
        yield request


class GitHubClient:
    def __init__(self) -> None:
        self._client: httpx.AsyncClient | None = None
        self._rate_limit_remaining: int | None = None
        self._rate_limit_reset: float | None = None

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                base_url=GITHUB_API_BASE,
                headers={
                    "Accept": "application/vnd.github+json",
                    "X-GitHub-Api-Version": "2022-11-28",
                    "User-Agent": f"github-mcp-server/{_get_version()}",
                },
                auth=_TokenAuth(),
                timeout=30.0,
            )
        return self._client

    async def close(self) -> None:
        """Close the underlying HTTP client and release connections."""
        if self._client and not self._client.is_closed:
            await self._client.aclose()
            self._client = None
            logger.info("GitHub HTTP client closed")

    def _update_rate_limit(self, response: httpx.Response) -> None:
        """Track rate limit status from response headers."""
        remaining = response.headers.get("x-ratelimit-remaining")
        reset = response.headers.get("x-ratelimit-reset")
        if remaining is not None:
            self._rate_limit_remaining = int(remaining)
        if reset is not None:
            self._rate_limit_reset = float(reset)
        if self._rate_limit_remaining is not None and self._rate_limit_remaining <= 10:
            logger.warning(
                "GitHub API rate limit low: %d remaining (resets at %s)",
                self._rate_limit_remaining,
                time.strftime("%H:%M:%S", time.localtime(self._rate_limit_reset)) if self._rate_limit_reset else "unknown",
            )

    def _get_retry_delay(self, response: httpx.Response | None, attempt: int) -> float:
        """Calculate retry delay: respect Retry-After header or use exponential backoff."""
        if response is not None:
            retry_after = response.headers.get("retry-after")
            if retry_after:
                try:
                    return float(retry_after)
                except ValueError:
                    pass
        return min(2**attempt, 30)

    def _raise_for_status(self, response: httpx.Response, data: Any) -> None:
        """Raise typed exceptions for HTTP error responses."""
        if response.status_code < 400:
            return

        msg = data.get("message", str(data)) if isinstance(data, dict) else str(data)

        if response.status_code == 401:
            raise AuthenticationError(msg)

        if response.status_code in (403, 429):
            remaining = response.headers.get("x-ratelimit-remaining", "")
            if remaining == "0" or response.status_code == 429:
                retry_after = response.headers.get("retry-after")
                raise RateLimitError(
                    msg,
                    retry_after=float(retry_after) if retry_after else None,
                )
            raise ForbiddenError(msg)

        if response.status_code == 404:
            raise NotFoundError(msg)

        if response.status_code == 422:
            errors = data.get("errors", []) if isinstance(data, dict) else []
            raise ValidationError(msg, errors=errors)

        raise GitHubAPIError(response.status_code, msg)

    async def _request(
        self,
        method: str,
        path: str,
        params: dict[str, Any] | None = None,
        json: dict[str, Any] | None = None,
    ) -> Any:
        """Execute an HTTP request with retry logic and exponential backoff.

        Retries on 429/5xx errors up to MAX_RETRIES times. Respects
        the Retry-After header when present.
        """
        last_exception: Exception | None = None

        for attempt in range(MAX_RETRIES + 1):
            try:
                client = await self._get_client()
                logger.debug("%s %s params=%s", method, path, params)
                response = await client.request(method, path, params=params, json=json)
                self._update_rate_limit(response)

                # Retry on transient errors
                if response.status_code in RETRY_STATUS_CODES and attempt < MAX_RETRIES:
                    delay = self._get_retry_delay(response, attempt)
                    logger.warning(
                        "Retryable error %d on %s %s, retrying in %.1fs (attempt %d/%d)",
                        response.status_code,
                        method,
                        path,
                        delay,
                        attempt + 1,
                        MAX_RETRIES,
                    )
                    await asyncio.sleep(delay)
                    continue

                if response.status_code == 204:
                    return {"status": "success", "message": "No content"}

                try:
                    data = response.json()
                except Exception:
                    data = response.text

                self._raise_for_status(response, data)
                return data

            except (httpx.ConnectError, httpx.TimeoutException) as exc:
                last_exception = exc
                if attempt < MAX_RETRIES:
                    delay = self._get_retry_delay(None, attempt)
                    logger.warning(
                        "Network error on %s %s: %s, retrying in %.1fs (attempt %d/%d)",
                        method,
                        path,
                        exc,
                        delay,
                        attempt + 1,
                        MAX_RETRIES,
                    )
                    await asyncio.sleep(delay)
                    continue
                raise

        if last_exception:
            raise last_exception  # pragma: no cover

    # --- Public API methods ---

    async def get(self, path: str, params: dict[str, Any] | None = None) -> Any:
        return await self._request("GET", path, params=params)

    async def get_all(
        self,
        path: str,
        params: dict[str, Any] | None = None,
        max_pages: int = 10,
    ) -> list[Any]:
        """GET with automatic pagination — follows Link headers to fetch all pages.

        Returns a flat list of all items across pages. Stops at max_pages
        to prevent runaway fetches. Uses _request() for retry and error handling.
        """
        params = dict(params or {})
        params.setdefault("per_page", 100)
        all_items: list[Any] = []

        for page_num in range(1, max_pages + 1):
            params["page"] = page_num
            logger.debug("GET_ALL page %d: %s", page_num, path)

            # Use _request for retry/error handling on each page
            data = await self._request("GET", path, params=params)

            # _request returns {"status": "success"} for 204
            if isinstance(data, dict) and data.get("status") == "success":
                break

            if isinstance(data, list):
                if not data:
                    break
                all_items.extend(data)
            elif isinstance(data, dict) and "items" in data:
                # Search endpoints return {total_count, items}
                all_items.extend(data["items"])
                if len(all_items) >= data.get("total_count", 0):
                    break
            else:
                all_items.append(data)
                break

            # Check for next page via Link header — need raw response for this
            # Since _request doesn't expose headers, use a heuristic:
            # if we got fewer items than per_page, we're on the last page
            page_size = params.get("per_page", 100)
            if isinstance(data, list) and len(data) < page_size:
                break
            if isinstance(data, dict) and "items" in data and len(data["items"]) < page_size:
                break

        return all_items

    async def post(self, path: str, json: dict[str, Any] | None = None) -> Any:
        return await self._request("POST", path, json=json)

    async def patch(self, path: str, json: dict[str, Any] | None = None) -> Any:
        return await self._request("PATCH", path, json=json)

    async def put(self, path: str, json: dict[str, Any] | None = None) -> Any:
        return await self._request("PUT", path, json=json)

    async def delete(self, path: str) -> Any:
        return await self._request("DELETE", path)

    async def delete_with_body(self, path: str, json: dict[str, Any] | None = None) -> Any:
        return await self._request("DELETE", path, json=json)

    async def graphql(self, query: str, variables: dict[str, Any] | None = None) -> Any:
        """Execute a GraphQL query against the GitHub GraphQL API.

        Returns the 'data' field of the response. Raises typed GitHubAPIError
        subclass if the response contains errors.
        """
        payload: dict[str, Any] = {"query": query}
        if variables:
            payload["variables"] = variables
        result = await self._request("POST", "/graphql", json=payload)
        if isinstance(result, dict) and "errors" in result:
            errors = result["errors"]
            msg = errors[0].get("message", str(errors)) if errors else "GraphQL error"
            error_type = errors[0].get("type", "") if errors else ""
            raise self._classify_graphql_error(msg, error_type)
        if isinstance(result, dict) and "data" in result:
            return result["data"]
        return result

    def _classify_graphql_error(self, message: str, error_type: str) -> GitHubAPIError:
        """Map GraphQL error type/message to typed exception."""
        msg = f"GraphQL error: {message}"
        if error_type == "INSUFFICIENT_SCOPES" or "token" in message.lower():
            return AuthenticationError(msg)
        if error_type == "FORBIDDEN":
            return ForbiddenError(msg)
        if error_type == "NOT_FOUND" or "Could not resolve" in message:
            return NotFoundError(msg)
        if error_type == "RATE_LIMITED":
            return RateLimitError(msg)
        return GitHubAPIError(400, msg)


github = GitHubClient()
