"""Input validation utilities for tool parameters.

Provides reusable validators that clamp numeric ranges and check
enum values before making API calls.
"""

from github_mcp.exceptions import GitHubMCPError


def clamp_per_page(per_page: int) -> int:
    """Clamp per_page to GitHub API limits (1-100)."""
    return max(1, min(per_page, 100))


def clamp_page(page: int) -> int:
    """Ensure page is at least 1."""
    return max(1, page)


VALID_STATES = {"open", "closed", "all"}
VALID_ISSUE_SORTS = {"created", "updated", "comments"}
VALID_PR_SORTS = {"created", "updated", "popularity", "long-running"}
VALID_REPO_SORTS = {"created", "updated", "pushed", "full_name"}
VALID_DIRECTIONS = {"asc", "desc"}
VALID_REPO_TYPES = {"all", "owner", "member", "public", "private", "forks", "sources"}
VALID_MERGE_METHODS = {"merge", "squash", "rebase"}
VALID_REVIEW_EVENTS = {"APPROVE", "REQUEST_CHANGES", "COMMENT"}
VALID_ORG_ROLES = {"all", "admin", "member"}
VALID_COLLAB_AFFILIATIONS = {"outside", "direct", "all"}
VALID_COLLAB_PERMISSIONS = {"pull", "triage", "push", "maintain", "admin"}
VALID_STATUS_STATES = {"error", "failure", "pending", "success"}
VALID_CHECK_STATUS_FILTERS = {"queued", "in_progress", "completed"}
VALID_SUBJECT_TYPES = {"line", "file"}
VALID_OWNER_TYPES = {"organization", "user"}
VALID_COMMENT_SORTS = {"created", "updated"}
VALID_SIDES = {"LEFT", "RIGHT"}
VALID_STAR_SORTS = {"created", "updated"}


def validate_enum(value: str, allowed: set[str], param_name: str) -> str:
    """Validate that value is in the allowed set.

    Returns the validated value. Raises GitHubMCPError if invalid.
    """
    if value not in allowed:
        raise GitHubMCPError(f"Invalid {param_name}: '{value}'. Must be one of: {', '.join(sorted(allowed))}")
    return value
