"""DrawingsLastDrawn. The text of each drawing as a tool last drew it, kept packed beside the render stamps, so what a person
changed on the drawing since can be told from what a tool drew (*DrawingMerge*, card 8821c7a75dd6)."""

from __future__ import annotations

import hashlib
import os
import zlib
from collections.abc import Callable
from pathlib import Path

from harness.graph.file_lines import long_path
from harness.process.file_swap import FileSwap
from harness.process.whole_path import whole_path

LAST_DRAWN_FOLDER = "last-drawn"
# The formats a person changes by hand on a canvas; a page a render saved, as of a UX mockup, is kept nowhere.
_DRAWINGS = frozenset({".drawio", ".whiteboard"})
# The quickest zlib packs: a story map of 1.5 MB in 15 ms, to a fifteenth of its size.
_PACKED_QUICKLY = 1
# How many letters of the hash of a drawing's path part its file from one of a drawing of the same name.
_HASH_LETTERS = 12


class DrawingsLastDrawn:
    """The text of each drawing as a tool last drew it, a packed file for each in the folder kept_in answers, read only for
    a draw of a drawing that holds a person's changes. With no folder to keep them in, as in a graph no session holds,
    nothing is kept, since the graph holds no text of a drawing itself (CDR 0006)."""

    def __init__(self, kept_in: Callable[[], Path | None]) -> None:
        self._kept_in = kept_in

    def keep(self, drawing: Path, text: bytes) -> None:
        """Keep text as what a tool last drew as the drawing."""
        file = self._file_of(drawing)
        if file is None:
            return
        long_path(file.parent).mkdir(parents=True, exist_ok=True)
        FileSwap(long_path(file)).write_bytes(zlib.compress(text, _PACKED_QUICKLY))

    def text_of(self, drawing: Path) -> bytes | None:
        """What a tool last drew as the drawing; none when it is not kept, or what is kept was cut off."""
        file = self._file_of(drawing)
        if file is None or not long_path(file).is_file():
            return None
        try:
            return zlib.decompress(long_path(file).read_bytes())
        except zlib.error:
            return None

    def let_go(self, drawing: Path) -> None:
        """Keep nothing of the drawing any more, once it is deleted."""
        file = self._file_of(drawing)
        if file is not None:
            long_path(file).unlink(missing_ok=True)

    def _file_of(self, drawing: Path) -> Path | None:
        """The file the drawing's text is kept in, named from the folder, so it stays true of a checkout moved with it."""
        folder = self._kept_in() if Path(drawing).suffix in _DRAWINGS else None
        if folder is None:
            return None
        resolved = whole_path(drawing)
        try:
            named = Path(os.path.relpath(resolved, whole_path(folder))).as_posix()
        except ValueError:
            # On another drive, which no path from the folder reaches.
            named = resolved.as_posix()
        return Path(folder) / LAST_DRAWN_FOLDER / f"{resolved.name}-{hashlib.sha256(named.encode('utf-8')).hexdigest()[:_HASH_LETTERS]}.z"
