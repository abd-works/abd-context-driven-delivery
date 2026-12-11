"""A whole file written by staging its text beside it and swapping it in (``FileSwap.write_text``): Windows refuses to
open a file to write it while a process maps it into memory, as ``git diff`` maps each tracked file it reads, with
``OSError [Errno 22] Invalid argument``; the swap waits that out instead (card ff092ef022bc)."""

import mmap
import shutil
import tempfile
import threading
import time
from pathlib import Path

from expects import be_a, equal, expect
from mamba import after, before, context, description, it

from harness.process.file_swap import FileSwap

# How long a reader keeps the file mapped before it lets go, as a git diff does for one file.
_MAPPED_SECONDS = 0.03


class _MappedFile:
    """A reader that maps the file into memory, as ``git diff`` does, and lets go after seconds, or when told."""

    def __init__(self, path: Path, seconds: float | None) -> None:
        self._file = open(path, "rb")
        self._mapped = mmap.mmap(self._file.fileno(), 0, access=mmap.ACCESS_READ)
        if seconds is not None:
            threading.Timer(seconds, self.let_go).start()

    def let_go(self) -> None:
        self._mapped.close()
        self._file.close()


with description("a file written whole by staging its text beside it") as self:
    with before.each:
        self.folder = Path(tempfile.mkdtemp(prefix="cdd-file-swap-"))
        self.file = self.folder / "edited-graph.json"
        self.file.write_text("before", encoding="utf-8")

    with after.each:
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("that nobody holds"):
        with before.each:
            FileSwap(self.file).write_text("one\r\ntwo\r\n", newline="")

        with it("should hold the text with its line endings as they were given"):
            expect(self.file.read_bytes()).to(equal(b"one\r\ntwo\r\n"))

        with it("should leave nothing beside it"):
            expect([path.name for path in self.folder.iterdir()]).to(equal(["edited-graph.json"]))

    # Card 684bf0955500: the story canvas copies screenshots and the files a screen needs, which are not all text.
    with context("written as bytes"):
        with before.each:
            FileSwap(self.file).write_bytes(b"\x89PNG\r\n")

        with it("should hold the bytes as they were given"):
            expect(self.file.read_bytes()).to(equal(b"\x89PNG\r\n"))

        with it("should leave nothing beside it"):
            expect([path.name for path in self.folder.iterdir()]).to(equal(["edited-graph.json"]))

    with context("in a folder not made yet"):
        with before.each:
            self.file = self.folder / "work" / "edited-graph.json"
            FileSwap(self.file).write_text("after")

        with it("should make the folder and hold the text"):
            expect(self.file.read_text(encoding="utf-8")).to(equal("after"))

    with context("that another reader maps into memory, then lets go"):
        with before.each:
            _MappedFile(self.file, _MAPPED_SECONDS)
            FileSwap(self.file).write_text("after")

        with it("should hold the text once the reader lets go"):
            expect(self.file.read_text(encoding="utf-8")).to(equal("after"))

        with it("should leave nothing beside it"):
            expect([path.name for path in self.folder.iterdir()]).to(equal(["edited-graph.json"]))

    with context("that another reader keeps mapped past the swap's seconds"):
        with before.each:
            reader = _MappedFile(self.file, None)
            try:
                FileSwap(self.file, seconds=_MAPPED_SECONDS).write_text("after")
                self.refused = None
            except PermissionError as refused:
                self.refused = refused
            finally:
                reader.let_go()

        with it("should refuse the write"):
            expect(self.refused).to(be_a(PermissionError))

        with it("should keep the text it held"):
            expect(self.file.read_text(encoding="utf-8")).to(equal("before"))

        with it("should leave nothing beside it"):
            expect([path.name for path in self.folder.iterdir()]).to(equal(["edited-graph.json"]))
