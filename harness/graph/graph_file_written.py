"""GraphFileWritten - what one save of a graph wrote: its saved file, the file's time and size then, its practices, and
the change log position it holds."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path


class GraphFileWrittenUnreadable(ValueError):
    """The note of a save a graph worker wrote cannot be read, so nobody can tell what the save wrote."""

    def __init__(self, note: Path, reason: str) -> None:
        super().__init__(f"the note of the graph's save at {note} cannot be read: {reason}")
        self.note = note


@dataclass(frozen=True)
class GraphFileWritten:
    """What one save of a graph wrote: the saved file (path), its time and size as the save left it (stamp), the
    practices it holds, and the position of the last change of the graph's change log it holds (log_position). A
    graph's kept worker writes it as a note beside its answer when its order saved the graph, so the cdd server counts
    that save as its own: the saved file holds the graph, nothing is left to write, the next save keeps the practices
    the file holds without reading it (card cfed10d7d049), and the change log drops the changes the file holds, as the
    server's own save drops them (card c72051e28691)."""

    path: Path
    stamp: tuple[int, int]
    practices: frozenset[str]
    log_position: int

    def written_at(self, note: str | Path) -> None:
        """Write this as the note at note, for the cdd server to read once the worker answers."""
        document = {"path": str(self.path), "stamp": list(self.stamp), "practices": sorted(self.practices), "log_position": self.log_position}
        Path(note).write_text(json.dumps(document), encoding="utf-8")

    @classmethod
    def from_note(cls, note: Path) -> GraphFileWritten | None:
        """The save the note at note says the worker made; none when there is no note, as an order that did not save
        leaves; *GraphFileWrittenUnreadable*, naming the note, when it cannot be read."""
        if not note.is_file():
            return None
        try:
            document = json.loads(note.read_text(encoding="utf-8"))
            time, size = document["stamp"]
            return cls(Path(document["path"]), (int(time), int(size)), frozenset(document["practices"]), int(document["log_position"]))
        except (ValueError, KeyError, TypeError) as unreadable:
            raise GraphFileWrittenUnreadable(note, str(unreadable)) from unreadable
