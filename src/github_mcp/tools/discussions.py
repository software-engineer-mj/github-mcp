"""Discussion tools: list, get, and browse discussion comments and categories via GraphQL."""

import json

from github_mcp import mcp
from github_mcp.client import github
from github_mcp.validators import clamp_per_page
from typing import Annotated

from pydantic import Field


@mcp.tool()
async def list_discussions(
    owner: Annotated[str, Field(description="Repository owner")],

    repo: Annotated[str, Field(description="Repository name")],

    first: Annotated[int, Field(description="Number of discussions to return (max 100)")] = 20,
    category_id: Annotated[str | None, Field(description="Filter by discussion category ID (get IDs from list_discussion_categories)")] = None,) -> str:
    """List discussions in a repository.
    """
    first = clamp_per_page(first)
    query = """
    query($owner: String!, $repo: String!, $first: Int!, $categoryId: ID) {
      repository(owner: $owner, name: $repo) {
        discussions(first: $first, categoryId: $categoryId, orderBy: {field: CREATED_AT, direction: DESC}) {
          nodes {
            number
            title
            author { login }
            category { name }
            createdAt
            updatedAt
            upvoteCount
            comments { totalCount }
            url
          }
        }
      }
    }
    """
    variables: dict = {"owner": owner, "repo": repo, "first": first}
    if category_id:
        variables["categoryId"] = category_id
    data = await github.graphql(query, variables=variables)
    nodes = data.get("repository", {}).get("discussions", {}).get("nodes", [])
    discussions = [
        {
            "number": d.get("number"),
            "title": d.get("title", ""),
            "author": d.get("author", {}).get("login", "") if d.get("author") else "",
            "category": d.get("category", {}).get("name", ""),
            "created_at": d.get("createdAt", ""),
            "updated_at": d.get("updatedAt", ""),
            "upvotes": d.get("upvoteCount", 0),
            "comments_count": d.get("comments", {}).get("totalCount", 0),
            "url": d.get("url", ""),
        }
        for d in nodes
    ]
    return json.dumps(discussions, indent=2, ensure_ascii=False)


@mcp.tool()
async def get_discussion(
    owner: Annotated[str, Field(description="Repository owner")],
    repo: Annotated[str, Field(description="Repository name")],
    number: Annotated[int, Field(description="Discussion number")],
) -> str:
    """Get details of a specific discussion.
    """
    query = """
    query($owner: String!, $repo: String!, $number: Int!) {
      repository(owner: $owner, name: $repo) {
        discussion(number: $number) {
          number
          title
          body
          author { login }
          category { name }
          createdAt
          updatedAt
          upvoteCount
          comments { totalCount }
          labels(first: 10) { nodes { name } }
          url
        }
      }
    }
    """
    data = await github.graphql(query, variables={"owner": owner, "repo": repo, "number": number})
    d = data.get("repository", {}).get("discussion", {})
    info = {
        "number": d.get("number"),
        "title": d.get("title", ""),
        "body": d.get("body", ""),
        "author": d.get("author", {}).get("login", "") if d.get("author") else "",
        "category": d.get("category", {}).get("name", ""),
        "created_at": d.get("createdAt", ""),
        "updated_at": d.get("updatedAt", ""),
        "upvotes": d.get("upvoteCount", 0),
        "comments_count": d.get("comments", {}).get("totalCount", 0),
        "labels": [la["name"] for la in d.get("labels", {}).get("nodes", [])],
        "url": d.get("url", ""),
    }
    return json.dumps(info, indent=2, ensure_ascii=False)


@mcp.tool()
async def get_discussion_comments(
    owner: Annotated[str, Field(description="Repository owner")],

    repo: Annotated[str, Field(description="Repository name")],

    number: Annotated[int, Field(description="Discussion number")],

    first: Annotated[int, Field(description="Number of comments to return (max 100)")] = 20,) -> str:
    """Get comments on a discussion.
    """
    first = clamp_per_page(first)
    query = """
    query($owner: String!, $repo: String!, $number: Int!, $first: Int!) {
      repository(owner: $owner, name: $repo) {
        discussion(number: $number) {
          comments(first: $first) {
            nodes {
              id
              body
              author { login }
              createdAt
              updatedAt
              upvoteCount
              replies(first: 5) {
                nodes {
                  body
                  author { login }
                  createdAt
                }
              }
            }
          }
        }
      }
    }
    """
    data = await github.graphql(query, variables={"owner": owner, "repo": repo, "number": number, "first": first})
    nodes = data.get("repository", {}).get("discussion", {}).get("comments", {}).get("nodes", [])
    comments = [
        {
            "id": c.get("id", ""),
            "body": c.get("body", ""),
            "author": c.get("author", {}).get("login", "") if c.get("author") else "",
            "created_at": c.get("createdAt", ""),
            "updated_at": c.get("updatedAt", ""),
            "upvotes": c.get("upvoteCount", 0),
            "replies": [
                {
                    "body": r.get("body", ""),
                    "author": r.get("author", {}).get("login", "") if r.get("author") else "",
                    "created_at": r.get("createdAt", ""),
                }
                for r in c.get("replies", {}).get("nodes", [])
            ],
        }
        for c in nodes
    ]
    return json.dumps(comments, indent=2, ensure_ascii=False)


@mcp.tool()
async def list_discussion_categories(
    owner: Annotated[str, Field(description="Repository owner")],
    repo: Annotated[str, Field(description="Repository name")],
) -> str:
    """List discussion categories for a repository.
    """
    query = """
    query($owner: String!, $repo: String!) {
      repository(owner: $owner, name: $repo) {
        discussionCategories(first: 25) {
          nodes {
            id
            name
            description
            emoji
            isAnswerable
          }
        }
      }
    }
    """
    data = await github.graphql(query, variables={"owner": owner, "repo": repo})
    nodes = data.get("repository", {}).get("discussionCategories", {}).get("nodes", [])
    categories = [
        {
            "id": c.get("id", ""),
            "name": c.get("name", ""),
            "description": c.get("description", ""),
            "emoji": c.get("emoji", ""),
            "is_answerable": c.get("isAnswerable", False),
        }
        for c in nodes
    ]
    return json.dumps(categories, indent=2, ensure_ascii=False)
