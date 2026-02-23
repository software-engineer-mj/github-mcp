"""GitHub MCP Server - Model Context Protocol server for the GitHub API.

Provides 72 tools across 21 categories for interacting with GitHub.
Uses the FastMCP pattern from the official MCP Python SDK.
"""

from mcp.server.fastmcp import FastMCP

from github_mcp.lifespan import lifespan

mcp = FastMCP(
    name="github",
    instructions="GitHub API interaction server. Provides tools for repositories, issues, pull requests, branches, and more.",
    lifespan=lifespan,
)
