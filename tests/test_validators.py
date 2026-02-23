"""Tests for input validation utilities."""

import pytest

from github_mcp.exceptions import GitHubMCPError
from github_mcp.validators import (
    VALID_COLLAB_PERMISSIONS,
    VALID_DIRECTIONS,
    VALID_MERGE_METHODS,
    VALID_ORG_ROLES,
    VALID_REVIEW_EVENTS,
    VALID_STATES,
    clamp_page,
    clamp_per_page,
    validate_enum,
)


class TestClampPerPage:
    def test_valid_value_unchanged(self):
        assert clamp_per_page(30) == 30

    def test_clamps_above_100(self):
        assert clamp_per_page(200) == 100

    def test_clamps_below_1(self):
        assert clamp_per_page(0) == 1
        assert clamp_per_page(-5) == 1

    def test_boundary_values(self):
        assert clamp_per_page(1) == 1
        assert clamp_per_page(100) == 100


class TestClampPage:
    def test_valid_page_unchanged(self):
        assert clamp_page(5) == 5

    def test_clamps_below_1(self):
        assert clamp_page(0) == 1
        assert clamp_page(-10) == 1

    def test_boundary_value(self):
        assert clamp_page(1) == 1


class TestValidateEnum:
    def test_valid_value_returned(self):
        assert validate_enum("open", VALID_STATES, "state") == "open"

    def test_invalid_value_raises_error(self):
        with pytest.raises(GitHubMCPError, match="Invalid state.*'invalid'"):
            validate_enum("invalid", VALID_STATES, "state")

    def test_error_message_includes_allowed_values(self):
        with pytest.raises(GitHubMCPError, match="all.*closed.*open"):
            validate_enum("bad", VALID_STATES, "state")


class TestEnumSets:
    def test_valid_states(self):
        assert {"open", "closed", "all"} == VALID_STATES

    def test_valid_directions(self):
        assert {"asc", "desc"} == VALID_DIRECTIONS

    def test_valid_merge_methods(self):
        assert {"merge", "squash", "rebase"} == VALID_MERGE_METHODS

    def test_valid_review_events(self):
        assert {"APPROVE", "REQUEST_CHANGES", "COMMENT"} == VALID_REVIEW_EVENTS

    def test_valid_org_roles(self):
        assert {"all", "admin", "member"} == VALID_ORG_ROLES

    def test_valid_collab_permissions(self):
        assert "pull" in VALID_COLLAB_PERMISSIONS
        assert "admin" in VALID_COLLAB_PERMISSIONS
