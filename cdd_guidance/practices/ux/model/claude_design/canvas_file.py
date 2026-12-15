"""A file of a story canvas version, as the render writes it: each page, the UX map it names its prototypes in, and
each file a screen needs copied into the version."""
from __future__ import annotations

from pathlib import Path

from harness.graph.file_lines import long_path
from harness.process.file_swap import FileSwap


class CanvasFileNotWritten(OSError):
    """A file of the canvas the system would not write, named in plain words with the reason it gave."""

    def __init__(self, path: Path, refused: OSError) -> None:
        reason = refused.strerror or str(refused)
        super().__init__(f"The story canvas could not write {path}: {reason}. Another program may hold the file or its "
                         f"folder open, such as an editor, a viewer or a git command; close it and render again.")
        self.path = path
        self.refused = refused


class CanvasFile:
    """One file of a canvas version, written whole: staged beside its place and swapped in (*FileSwap*), so a reader,
    or a git diff that maps the page into memory, never meets half a page and never stops the write with
    ``OSError [Errno 22] Invalid argument``; reached through its extended-length path when its path is too long for a
    plain Windows path (``long_path``). A write the system still refuses raises *CanvasFileNotWritten*, naming the
    file, never a bare system error."""

    def __init__(self, path: Path) -> None:
        self.path = Path(path)

    def reached(self) -> Path:
        """The path the disk is reached through: the extended-length form when the plain path is too long."""
        return long_path(self.path)

    def write_text(self, text: str) -> Path:
        """Write text, in UTF-8, as the whole file, making its folder when there is none; answer its path."""
        return self._written(lambda swap: swap.write_text(text))

    def copy_from(self, source: Path) -> Path:
        """Write the bytes of the file source as the whole file, making its folder when there is none; answer its path."""
        return self._written(lambda swap: swap.write_bytes(long_path(source).read_bytes()))

    def _written(self, write) -> Path:
        try:
            write(FileSwap(self.reached()))
        except OSError as refused:
            raise CanvasFileNotWritten(self.path, refused) from refused
        return self.path
