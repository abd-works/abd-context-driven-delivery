"""A toolset whose module puts a book on the shelf as it is imported, as a practice's package registers it."""
from __future__ import annotations

from harness.agent_tools.agent_tools import agent_tool, agent_toolset
from harness.mcp._examples.made_after_imports.shelf import BOOKS_ON_SHELF
from harness.mcp.mcp_annotations import mcp

BOOKS_ON_SHELF.append("Dune")


@agent_toolset
class Till:
    """Takes the money for a book."""

    @mcp
    @agent_tool
    def total(self) -> int:
        """What the till holds."""
        return 0
