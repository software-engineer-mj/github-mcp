"""Server lifespan management for the GitHub MCP server.

Handles graceful startup/shutdown of the HTTP client.
"""

import logging
import os
from contextlib import asynccontextmanager

from mcp.server.fastmcp import FastMCP

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(server: FastMCP):
    """Manage the GitHub MCP server lifecycle."""
    from github_mcp.client import github

    if not os.environ.get("GITHUB_TOKEN"):
        logger.warning(
            "GITHUB_TOKEN is not set. All API requests will be unauthenticated and severely rate-limited."
        )

    logger.info("GitHub MCP server started")
    yield
    await github.close()
    logger.info("GitHub MCP server shut down")
