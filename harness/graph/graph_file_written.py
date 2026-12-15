"""GraphFileWritten - what one save of a graph wrote: its saved file, the file's time and size then, its practices, and
the change log position it holds."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class GraphFileWritten:
    """What one save of a graph wrote: the saved file (path), its time and size as the save left it (stamp), the
    practices it holds, and the position of the last change of the graph's change log it holds (log_position). The
    next save keeps the practices the file holds without reading it (card cfed10d7d049), and the change log drops the
    changes the file holds, as its own save drops them (card c72051e28691)."""

    path: Path
    stamp: tuple[int, int]
    practices: frozenset[str]
    log_position: int
