"""The files a piece of work reads from disk, for the examples that say which it reads, and which it leaves."""

import sys
from collections.abc import Iterator
from contextlib import ExitStack, contextmanager
from pathlib import Path
from unittest.mock import patch

from harness.process import file_calls


@contextmanager
def files_read() -> Iterator[list[Path]]:
    """Each file read whole while the block runs, as text or as bytes, by its whole path: through ``Path`` and through
    ``file_calls.bytes_read``, which reads a file without handing the interpreter on, wherever a module took it in by
    its name."""
    read: list[Path] = []

    def noted_path(path: object) -> None:
        read.append(Path(str(path).replace("\\\\?\\", "")).resolve())

    def noting(method: object) -> object:
        def noted(path: Path, *arguments: object, **named: object) -> object:
            noted_path(path)
            return method(path, *arguments, **named)

        return noted

    plain_bytes_read = file_calls.bytes_read

    def noted_bytes_read(path: Path | str) -> bytes | None:
        data = plain_bytes_read(path)
        # None has the caller read the file the plain way, through Path, which notes it there.
        if data is not None:
            noted_path(path)
        return data

    with ExitStack() as patches:
        patches.enter_context(patch.object(Path, "read_text", noting(Path.read_text)))
        patches.enter_context(patch.object(Path, "read_bytes", noting(Path.read_bytes)))
        for module in [module for module in list(sys.modules.values()) if getattr(module, "bytes_read", None) is plain_bytes_read]:
            patches.enter_context(patch.object(module, "bytes_read", noted_bytes_read))
        yield read
