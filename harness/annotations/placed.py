"""Placed. The mark on a tool that adds a node, naming the argument it takes the node's place by: the path of the
sibling the node goes just before. The knowledge graph's base marks every ``new_<type>`` tool it publishes with the
argument it declares (``DeclaredTools``), and the language adapter reads the mark, never an argument's name, to leave
the place out of a form and send it from a page's + (``ChildKind.edit``)."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

# The attribute the mark is kept in on the tool, which a wrapper made with functools.wraps carries.
_MARK = "placed_by"


class Placed:
    """*Placed* is the mark on a tool that adds a node at a place: the argument it takes the place by."""

    @staticmethod
    def mark(tool: Callable[..., Any], argument: str) -> None:
        """Mark tool as taking the place of the node it adds by argument."""
        setattr(tool, _MARK, argument)

    @staticmethod
    def by(tool: Callable[..., Any]) -> str:
        """The argument tool takes the place of the node it adds by; empty for a tool not marked."""
        return getattr(tool, _MARK, "")
