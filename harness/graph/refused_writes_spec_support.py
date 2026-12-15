"""Writes the system refuses, for the examples of an edit that fails partway."""

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from harness.graph import file_texts
from harness.process.file_swap import FileSwap


@contextmanager
def writes_refused(*files: Path) -> Iterator[None]:
    """Have the system refuse each write of files through a graph's texts, as it does a file another program holds
    open."""
    held = {file.resolve() for file in files}

    class Refusing(FileSwap):
        def write_bytes(self, data: bytes) -> None:
            if self._target.resolve() in held:
                raise PermissionError(13, "the file is held open", str(self._target))
            super().write_bytes(data)

    file_texts.FileSwap = Refusing
    try:
        yield
    finally:
        file_texts.FileSwap = FileSwap
