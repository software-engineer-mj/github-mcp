"""Projects V2 tools: list and view GitHub Projects (new project experience) via GraphQL.

These are separate from the classic project tools in projects.py.
Classic project tools are kept for backward compatibility.
"""

import json

from github_mcp import mcp
from github_mcp.client import github
from github_mcp.validators import VALID_OWNER_TYPES, clamp_per_page, validate_enum
from typing import Annotated

from pydantic import Field


@mcp.tool()
async def list_projects_v2(
    owner: Annotated[str, Field(description="Organization or username")],

    owner_type: Annotated[str, Field(description="Owner type (organization, user)")] = "organization",
    first: Annotated[int, Field(description="Number of projects to return (max 100)")] = 20,) -> str:
    """List Projects V2 for an organization or user.
    """
    validate_enum(owner_type, VALID_OWNER_TYPES, "owner_type")
    first = clamp_per_page(first)

    owner_field = "organization" if owner_type == "organization" else "user"
    query = f"""
    query($owner: String!, $first: Int!) {{
      {owner_field}(login: $owner) {{
        projectsV2(first: $first, orderBy: {{field: UPDATED_AT, direction: DESC}}) {{
          nodes {{
            id
            number
            title
            shortDescription
            public
            closed
            createdAt
            updatedAt
            url
          }}
        }}
      }}
    }}
    """
    data = await github.graphql(query, variables={"owner": owner, "first": first})
    nodes = data.get(owner_field, {}).get("projectsV2", {}).get("nodes", [])
    projects = [
        {
            "id": p.get("id", ""),
            "number": p.get("number"),
            "title": p.get("title", ""),
            "short_description": p.get("shortDescription", ""),
            "public": p.get("public", False),
            "closed": p.get("closed", False),
            "created_at": p.get("createdAt", ""),
            "updated_at": p.get("updatedAt", ""),
            "url": p.get("url", ""),
        }
        for p in nodes
    ]
    return json.dumps(projects, indent=2, ensure_ascii=False)


@mcp.tool()
async def get_project_v2(
    owner: Annotated[str, Field(description="Organization or username")],

    project_number: Annotated[int, Field(description="Project number")],

    owner_type: Annotated[str, Field(description="Owner type (organization, user)")] = "organization",) -> str:
    """Get details of a specific Project V2.
    """
    validate_enum(owner_type, VALID_OWNER_TYPES, "owner_type")

    owner_field = "organization" if owner_type == "organization" else "user"
    query = f"""
    query($owner: String!, $number: Int!) {{
      {owner_field}(login: $owner) {{
        projectV2(number: $number) {{
          id
          number
          title
          shortDescription
          readme
          public
          closed
          createdAt
          updatedAt
          items {{ totalCount }}
          url
        }}
      }}
    }}
    """
    data = await github.graphql(query, variables={"owner": owner, "number": project_number})
    p = data.get(owner_field, {}).get("projectV2", {})
    info = {
        "id": p.get("id", ""),
        "number": p.get("number"),
        "title": p.get("title", ""),
        "short_description": p.get("shortDescription", ""),
        "readme": p.get("readme", ""),
        "public": p.get("public", False),
        "closed": p.get("closed", False),
        "created_at": p.get("createdAt", ""),
        "updated_at": p.get("updatedAt", ""),
        "items_count": p.get("items", {}).get("totalCount", 0),
        "url": p.get("url", ""),
    }
    return json.dumps(info, indent=2, ensure_ascii=False)


@mcp.tool()
async def list_project_v2_items(
    owner: Annotated[str, Field(description="Organization or username")],

    project_number: Annotated[int, Field(description="Project number")],

    owner_type: Annotated[str, Field(description="Owner type (organization, user)")] = "organization",
    first: Annotated[int, Field(description="Number of items to return (max 100)")] = 20,) -> str:
    """List items in a Project V2 (issues, PRs, and draft items).
    """
    validate_enum(owner_type, VALID_OWNER_TYPES, "owner_type")
    first = clamp_per_page(first)

    owner_field = "organization" if owner_type == "organization" else "user"
    query = f"""
    query($owner: String!, $number: Int!, $first: Int!) {{
      {owner_field}(login: $owner) {{
        projectV2(number: $number) {{
          items(first: $first) {{
            nodes {{
              id
              type
              createdAt
              updatedAt
              content {{
                ... on Issue {{
                  number
                  title
                  state
                  url
                }}
                ... on PullRequest {{
                  number
                  title
                  state
                  url
                }}
                ... on DraftIssue {{
                  title
                  body
                }}
              }}
            }}
          }}
        }}
      }}
    }}
    """
    data = await github.graphql(query, variables={"owner": owner, "number": project_number, "first": first})
    nodes = data.get(owner_field, {}).get("projectV2", {}).get("items", {}).get("nodes", [])
    items = []
    for item in nodes:
        content = item.get("content") or {}
        items.append(
            {
                "id": item.get("id", ""),
                "type": item.get("type", ""),
                "created_at": item.get("createdAt", ""),
                "updated_at": item.get("updatedAt", ""),
                "content": {
                    "number": content.get("number"),
                    "title": content.get("title", ""),
                    "state": content.get("state"),
                    "url": content.get("url", ""),
                    "body": content.get("body"),
                },
            }
        )
    return json.dumps(items, indent=2, ensure_ascii=False)
