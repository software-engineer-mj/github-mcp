"""Custom exception hierarchy for the GitHub MCP server.

Provides fine-grained error types so that callers can distinguish
between authentication failures, rate limits, missing resources,
and other API errors programmatically.
"""


class GitHubMCPError(Exception):
    """Base exception for all GitHub MCP errors."""


class GitHubAPIError(GitHubMCPError):
    """Error returned by the GitHub REST API."""

    def __init__(self, status_code: int, message: str, details: dict | None = None):
        self.status_code = status_code
        self.message = message
        self.details = details or {}
        super().__init__(f"GitHub API error ({status_code}): {message}")


class AuthenticationError(GitHubAPIError):
    """401 Unauthorized — invalid or missing token."""

    def __init__(self, message: str = "Bad credentials", details: dict | None = None):
        super().__init__(401, f"{message} - Check your GITHUB_TOKEN", details)


class ForbiddenError(GitHubAPIError):
    """403 Forbidden — insufficient permissions."""

    def __init__(self, message: str = "Forbidden", details: dict | None = None):
        super().__init__(403, f"{message} - Insufficient permissions", details)


class RateLimitError(GitHubAPIError):
    """403/429 — API rate limit exceeded."""

    def __init__(
        self,
        message: str = "Rate limit exceeded",
        retry_after: float | None = None,
        details: dict | None = None,
    ):
        self.retry_after = retry_after
        super().__init__(429, message, details)


class NotFoundError(GitHubAPIError):
    """404 Not Found — resource does not exist."""

    def __init__(self, message: str = "Not Found", details: dict | None = None):
        super().__init__(404, f"{message} - Resource not found", details)


class ValidationError(GitHubAPIError):
    """422 Unprocessable Entity — validation failed."""

    def __init__(self, message: str = "Validation Failed", errors: list | None = None, details: dict | None = None):
        self.errors = errors or []
        detail_msg = f"{message} - {self.errors}" if self.errors else message
        super().__init__(422, detail_msg, details)
