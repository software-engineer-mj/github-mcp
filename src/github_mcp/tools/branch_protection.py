"""Branch protection tools: get, update, and delete branch protection rules."""

import json

from github_mcp import mcp
from github_mcp.client import github
from typing import Annotated

from pydantic import Field


def _format_protection(data: dict) -> dict:
    """Extract branch protection details into a readable structure."""
    result: dict = {}

    # Required status checks
    status_checks = data.get("required_status_checks")
    if status_checks:
        result["required_status_checks"] = {
            "strict": status_checks.get("strict", False),
            "contexts": status_checks.get("contexts", []),
        }

    # Required pull request reviews
    pr_reviews = data.get("required_pull_request_reviews")
    if pr_reviews:
        result["required_pull_request_reviews"] = {
            "dismiss_stale_reviews": pr_reviews.get("dismiss_stale_reviews", False),
            "require_code_owner_reviews": pr_reviews.get("require_code_owner_reviews", False),
            "required_approving_review_count": pr_reviews.get("required_approving_review_count", 0),
            "require_last_push_approval": pr_reviews.get("require_last_push_approval", False),
        }

    # Enforce admins
    enforce_admins = data.get("enforce_admins")
    if enforce_admins:
        result["enforce_admins"] = enforce_admins.get("enabled", False)

    # Required linear history
    linear_history = data.get("required_linear_history")
    if linear_history:
        result["required_linear_history"] = linear_history.get("enabled", False)

    # Allow force pushes
    force_pushes = data.get("allow_force_pushes")
    if force_pushes:
        result["allow_force_pushes"] = force_pushes.get("enabled", False)

    # Allow deletions
    deletions = data.get("allow_deletions")
    if deletions:
        result["allow_deletions"] = deletions.get("enabled", False)

    # Block creations
    block_creations = data.get("block_creations")
    if block_creations:
        result["block_creations"] = block_creations.get("enabled", False)

    # Required conversation resolution
    conversation = data.get("required_conversation_resolution")
    if conversation:
        result["required_conversation_resolution"] = conversation.get("enabled", False)

    # Required signatures
    signatures = data.get("required_signatures")
    if signatures:
        result["required_signatures"] = signatures.get("enabled", False)

    # Lock branch
    lock_branch = data.get("lock_branch")
    if lock_branch:
        result["lock_branch"] = lock_branch.get("enabled", False)

    return result


@mcp.tool()
async def get_branch_protection(
    owner: Annotated[str, Field(description="Repository owner")],

    repo: Annotated[str, Field(description="Repository name")],

    branch: Annotated[str, Field(description="Branch name (e.g. 'main')")],
) -> str:
    """Get branch protection rules for a branch.
    """
    data = await github.get(f"/repos/{owner}/{repo}/branches/{branch}/protection")
    result = _format_protection(data)
    result["branch"] = branch
    return json.dumps(result, indent=2, ensure_ascii=False)


@mcp.tool()
async def update_branch_protection(
    owner: Annotated[str, Field(description="Repository owner")],

    repo: Annotated[str, Field(description="Repository name")],

    branch: Annotated[str, Field(description="Branch name (e.g. 'main')")],

    required_status_checks_strict: Annotated[bool, Field(description="Require branches to be up to date before merging")] = False,
    required_status_checks_contexts: Annotated[list[str] | None, Field(description="List of status check contexts required (e.g. ['ci/tests'])")] = None,
    enforce_admins: Annotated[bool, Field(description="Enforce restrictions for administrators")] = False,
    required_approving_review_count: Annotated[int, Field(description="Number of required approving reviews (0-6)")] = 0,
    dismiss_stale_reviews: Annotated[bool, Field(description="Dismiss stale pull request approvals when new commits are pushed")] = False,
    require_code_owner_reviews: Annotated[bool, Field(description="Require review from code owners")] = False,
    require_last_push_approval: Annotated[bool, Field(description="Require approval from someone other than the last pusher")] = False,
    required_linear_history: Annotated[bool, Field(description="Require linear commit history (no merge commits)")] = False,
    allow_force_pushes: Annotated[bool, Field(description="Allow force pushes to the protected branch")] = False,
    allow_deletions: Annotated[bool, Field(description="Allow the protected branch to be deleted")] = False,
    block_creations: Annotated[bool, Field(description="Block branch creation that matches the protection pattern")] = False,
    required_conversation_resolution: Annotated[bool, Field(description="Require conversation resolution before merging")] = False,
    lock_branch: Annotated[bool, Field(description="Lock the branch (make it read-only)")] = False,) -> str:
    """Update branch protection rules for a branch.
    """
    contexts = required_status_checks_contexts or []

    # Build required_status_checks (null disables)
    required_status_checks = None
    if contexts or required_status_checks_strict:
        required_status_checks = {
            "strict": required_status_checks_strict,
            "contexts": contexts,
        }

    # Build required_pull_request_reviews (null disables)
    required_pull_request_reviews = None
    if required_approving_review_count > 0 or dismiss_stale_reviews or require_code_owner_reviews or require_last_push_approval:
        required_pull_request_reviews = {
            "dismiss_stale_reviews": dismiss_stale_reviews,
            "require_code_owner_reviews": require_code_owner_reviews,
            "required_approving_review_count": max(0, min(required_approving_review_count, 6)),
            "require_last_push_approval": require_last_push_approval,
        }

    payload = {
        "required_status_checks": required_status_checks,
        "enforce_admins": enforce_admins,
        "required_pull_request_reviews": required_pull_request_reviews,
        "restrictions": None,
        "required_linear_history": required_linear_history,
        "allow_force_pushes": allow_force_pushes,
        "allow_deletions": allow_deletions,
        "block_creations": block_creations,
        "required_conversation_resolution": required_conversation_resolution,
        "lock_branch": lock_branch,
    }

    data = await github.put(f"/repos/{owner}/{repo}/branches/{branch}/protection", json=payload)
    result = _format_protection(data)
    result["branch"] = branch
    result["status"] = "updated"
    return json.dumps(result, indent=2, ensure_ascii=False)


@mcp.tool()
async def delete_branch_protection(
    owner: Annotated[str, Field(description="Repository owner")],

    repo: Annotated[str, Field(description="Repository name")],

    branch: Annotated[str, Field(description="Branch name (e.g. 'main')")],
) -> str:
    """Delete branch protection rules for a branch.
    """
    await github.delete(f"/repos/{owner}/{repo}/branches/{branch}/protection")
    return json.dumps(
        {"branch": branch, "status": "protection_deleted"},
        indent=2,
        ensure_ascii=False,
    )
