"""A toolset that can be made only once another toolset's module has filled the register it reads, as the Graph is made
only once a practice's module has registered the practices with PRACTICE_CATALOGUE (card 37ec4aa6804e)."""
from __future__ import annotations

from harness.agent_tools.agent_tools import agent_tool, agent_toolset
from harness.mcp.mcp_annotations import mcp

# The books each module that sells them puts on the shelf as it is imported.
BOOKS_ON_SHELF: list[str] = []


class ShelfEmpty(LookupError):
    """The shelf was made before any module put a book on it."""


@agent_toolset
class Shelf:
    """The books on the shelf, which it needs one at least of to be made."""

    def __init__(self) -> None:
        if not BOOKS_ON_SHELF:
            raise ShelfEmpty("no book is on the shelf; import the module that puts them there")
        self._books = list(BOOKS_ON_SHELF)

    @mcp
    @agent_tool
    def count(self) -> int:
        """How many books are on the shelf."""
        return len(self._books)
