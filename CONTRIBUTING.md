# Contributing to GitHub MCP Server

Thank you for your interest in contributing! This guide will help you get started.

## Development Setup

```bash
git clone https://github.com/software-engineer-mj/github-mcp.git
cd github-mcp
uv sync --dev
```

## Making Changes

1. Create a branch from `main`:
   ```bash
   git checkout -b feature/your-feature
   ```

2. Make your changes and ensure quality:
   ```bash
   # Run tests
   uv run pytest tests/ -v

   # Lint
   uv run ruff check src/ tests/

   # Format
   uv run ruff format src/ tests/

   # Type check
   uv run mypy src/
   ```

3. Commit your changes with a clear message and open a pull request.

## Adding a New Tool

1. Find the appropriate module in `src/github_mcp/tools/` (or create a new one)
2. Add your tool function with the `@mcp.tool()` decorator. Use `Annotated[type, Field(description="...")]` for parameter descriptions:

   **REST API tool example:**
   ```python
   import json
   from typing import Annotated

   from pydantic import Field

   from github_mcp import mcp
   from github_mcp.client import github
   from github_mcp.validators import clamp_page, clamp_per_page

   @mcp.tool()
   async def your_tool(
       owner: Annotated[str, Field(description="Repository owner")],
       repo: Annotated[str, Field(description="Repository name")],
       per_page: Annotated[int, Field(description="Results per page (max 100)")] = 30,
       page: Annotated[int, Field(description="Page number")] = 1,
   ) -> str:
       """Description of what this tool does."""
       data = await github.get(
           f"/repos/{owner}/{repo}/something",
           params={"per_page": clamp_per_page(per_page), "page": clamp_page(page)},
       )
       result = [{"id": item["id"], "name": item["name"]} for item in data]
       return json.dumps(result, indent=2, ensure_ascii=False)
   ```

   **GraphQL tool example** (for features like Discussions, Projects V2):
   ```python
   @mcp.tool()
   async def your_graphql_tool(
       owner: Annotated[str, Field(description="Repository owner")],
       repo: Annotated[str, Field(description="Repository name")],
   ) -> str:
       """Description of what this tool does."""
       query = """
       query($owner: String!, $repo: String!) {
         repository(owner: $owner, name: $repo) {
           someField { nodes { id name } }
         }
       }
       """
       data = await github.graphql(query, variables={"owner": owner, "repo": repo})
       nodes = data.get("repository", {}).get("someField", {}).get("nodes", [])
       return json.dumps(nodes, indent=2, ensure_ascii=False)
   ```

   Exceptions from `github.get()`/`github.graphql()` propagate to FastMCP, which converts them to MCP error responses automatically.
3. Add tests in `tests/tools/test_<module>.py`
4. Run the full test suite to verify

## Code Style

- Follow existing patterns in the codebase
- Use `ruff` for linting and formatting (configured in `pyproject.toml`)
- Line length limit: 120 characters
- All tool functions must be `async`

## Reporting Issues

- Use GitHub Issues to report bugs or suggest features
- Include steps to reproduce for bugs
- For security vulnerabilities, see [SECURITY.md](SECURITY.md)
