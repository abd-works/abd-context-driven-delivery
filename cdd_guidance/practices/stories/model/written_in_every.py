"""WrittenInEvery. An edit of the steps of a scenario is written in every block the story tests write them in, or in none:
a step's path is its place, so a change written in one block and waiting for another would, made again by a synch, take
out or move the step that now stands there in the first (card d8a4494eed73)."""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING

from harness.graph.files_of_edit import FilesOfEdit

if TYPE_CHECKING:
    from harness.graph.graph import Graph


class _LeftOneUnwritten(Exception):
    """One of the blocks was not written, so those written are put back."""


def written_in_every(graph: Graph, write: Callable[[], bool]) -> bool:
    """Run write, which writes one change in several blocks and answers whether each took it; when one did not, or write
    fails, each file it wrote holds what it did before, and graph reads it again (*FilesOfEdit*)."""
    try:
        with FilesOfEdit(graph).or_taken_back():
            if not write():
                raise _LeftOneUnwritten
    except _LeftOneUnwritten:
        return False
    return True
