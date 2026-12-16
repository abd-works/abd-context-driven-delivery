"""DrawnFile - a file a format draws a practice's nodes in, a draw.io drawing or a whiteboard, read for whether it holds
one at all."""

from __future__ import annotations

from pathlib import Path

from harness.drawio.drawio import DrawioFile, UnreadableDrawio
from harness.graph.drawn_mark import suffix_of
from harness.markdown.format import Format
from harness.whiteboard.whiteboard import UnreadableBoard, Whiteboard


class DrawnFile:
    """A file a format draws a practice's nodes in: a draw.io drawing or a whiteboard. A write onto one keeps what only
    the file holds (*KeptDocument*), and refuses one it cannot read, so text written over it that is no drawing or board
    is no hand edit for the graph to keep: kept as one, a synch said the file was changed by hand rather than that it
    cannot be read (card 84a709f18acd)."""

    _READERS = {Format("drawio").extension: DrawioFile.from_text, Whiteboard.SUFFIX: Whiteboard.from_text}

    def __init__(self, path: Path) -> None:
        self._path = Path(path)

    @property
    def cannot_be_read(self) -> bool:
        """Whether the file is a drawing or board whose text does not read as one; never for a file of another kind, nor
        for one that is not there."""
        read = self._READERS.get(suffix_of(self._path))
        if read is None or not self._path.is_file():
            return False
        try:
            read(self._path.read_text(encoding="utf-8"))
        except (UnreadableDrawio, UnreadableBoard, UnicodeDecodeError):
            return True
        return False
