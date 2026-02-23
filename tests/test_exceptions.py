"""Tests for the custom exception hierarchy."""

from github_mcp.exceptions import (
    AuthenticationError,
    ForbiddenError,
    GitHubAPIError,
    GitHubMCPError,
    NotFoundError,
    RateLimitError,
    ValidationError,
)


class TestExceptionHierarchy:
    def test_all_exceptions_inherit_from_base(self):
        assert issubclass(GitHubAPIError, GitHubMCPError)
        assert issubclass(AuthenticationError, GitHubAPIError)
        assert issubclass(ForbiddenError, GitHubAPIError)
        assert issubclass(RateLimitError, GitHubAPIError)
        assert issubclass(NotFoundError, GitHubAPIError)
        assert issubclass(ValidationError, GitHubAPIError)


class TestGitHubAPIError:
    def test_stores_status_code_and_message(self):
        err = GitHubAPIError(500, "Internal Server Error")
        assert err.status_code == 500
        assert err.message == "Internal Server Error"
        assert "500" in str(err)
        assert "Internal Server Error" in str(err)

    def test_defaults_details_to_empty_dict(self):
        err = GitHubAPIError(500, "Error")
        assert err.details == {}


class TestAuthenticationError:
    def test_has_401_status_code(self):
        err = AuthenticationError()
        assert err.status_code == 401
        assert "GITHUB_TOKEN" in str(err)

    def test_custom_message(self):
        err = AuthenticationError("Token expired")
        assert "Token expired" in str(err)


class TestForbiddenError:
    def test_has_403_status_code(self):
        err = ForbiddenError()
        assert err.status_code == 403
        assert "Insufficient permissions" in str(err)


class TestRateLimitError:
    def test_has_429_status_code(self):
        err = RateLimitError()
        assert err.status_code == 429

    def test_stores_retry_after(self):
        err = RateLimitError("Too many requests", retry_after=60.0)
        assert err.retry_after == 60.0


class TestNotFoundError:
    def test_has_404_status_code(self):
        err = NotFoundError()
        assert err.status_code == 404
        assert "Resource not found" in str(err)


class TestValidationError:
    def test_has_422_status_code(self):
        err = ValidationError()
        assert err.status_code == 422

    def test_stores_errors_list(self):
        errors = [{"field": "name", "code": "already_exists"}]
        err = ValidationError("Validation Failed", errors=errors)
        assert err.errors == errors
        assert "already_exists" in str(err)
