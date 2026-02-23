"""Entry point for the GitHub MCP server.

Auto-discovers and imports all tool modules under github_mcp.tools/
to trigger registration, then starts the server with stdio transport.

Usage:
    python -m github_mcp
"""

import importlib
import logging
import os
import pkgutil
import sys

_log_level = os.environ.get("GITHUB_MCP_LOG_LEVEL", "INFO")
logging.basicConfig(
    level=getattr(logging, _log_level.upper(), logging.INFO),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[logging.StreamHandler(sys.stderr)],
)
logger = logging.getLogger(__name__)

import github_mcp.tools  # noqa: E402
from github_mcp import mcp  # noqa: E402

# Auto-discover and import all tool modules under github_mcp.tools
for module_info in pkgutil.iter_modules(github_mcp.tools.__path__):
    importlib.import_module(f"github_mcp.tools.{module_info.name}")
    logger.debug("Registered tool module: %s", module_info.name)


def main() -> None:
    transport = os.environ.get("GITHUB_MCP_TRANSPORT", "stdio")
    logger.info("Starting GitHub MCP Server (transport=%s)", transport)
    mcp.run(transport=transport)


if __name__ == "__main__":
    main()
