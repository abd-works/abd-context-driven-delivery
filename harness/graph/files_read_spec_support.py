"""The files a piece of work reads from disk, for the examples that say which it reads, and which it leaves."""

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch


@contextmanager
def files_read() -> Iterator[list[Path]]:
    """Each file read whole while the block runs, as text or as bytes, by its whole path."""
    read: list[Path] = []

    def noting(method: object) -> object:
        def noted(path: Path, *arguments: object, **named: object) -> object:
            read.append(Path(str(path).replace("\\\\?\\", "")).resolve())
            return method(path, *arguments, **named)

        return noted

    with patch.object(Path, "read_text", noting(Path.read_text)), patch.object(Path, "read_bytes", noting(Path.read_bytes)):
        yield read
