"""DocumentsRead: when each document a practice's reading read was last written, so the reading reads it again once it
was written since."""

from __future__ import annotations

from pathlib import Path

from harness.graph.file_lines import long_path
from harness.process.texts_waiting import mark_waiting


class DocumentsRead:
    """The documents a practice's reading read, each with when it was last written and its size as they were when it
    was read. A refresh a chat's call asks for is read in a worker process, which hands this process the document's
    nodes but not the model it read, so a reading that keeps the model of each document asks here whether a document
    was written since, and reads it again when it was."""

    def __init__(self) -> None:
        self._written_at: dict[str, tuple[int, int, int]] = {}

    def read(self, relative: str, file: Path) -> None:
        """Remember file, named relative from the reading's root, as it is now: the reading just read it. A file gone
        since is remembered as never written, so it is read again if it comes back."""
        if not long_path(file).is_file():
            self._written_at.pop(relative, None)
            return
        self._written_at[relative] = _written_at(file)

    def is_written_since(self, relative: str, file: Path) -> bool:
        """Whether file, named relative from the reading's root, was written since the reading read it; a file that is
        gone was not, so the model read from it stays until a read leaves it out."""
        return long_path(file).is_file() and _written_at(file) != self._written_at.get(relative)

    def forget(self) -> None:
        """Forget every document: the reading reads them all again."""
        self._written_at = {}


def _written_at(file: Path) -> tuple[int, int, int]:
    """When file was last written, its size, and the text it waits to be written with (``mark_waiting``): a change to any
    says it was written again."""
    stat = long_path(file).stat()
    return stat.st_mtime_ns, stat.st_size, mark_waiting(file)
