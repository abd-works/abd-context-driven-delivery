"""A whole file written by staging its text beside it and swapping it in (``FileSwap.write_text``): Windows refuses to
open a file to write it while a process maps it into memory, as ``git diff`` maps each tracked file it reads, with
``OSError [Errno 22] Invalid argument``; the swap waits that out instead (card ff092ef022bc)."""

import mmap
import shutil
import stat
import threading
import time
from pathlib import Path

from expects import be_a, be_below, equal, expect
from mamba import after, before, context, description, it

from harness.process.file_swap import FileSwap
from space.session.spec_support.spec_folders import SPEC_FOLDERS

# How long a reader keeps the file mapped before it lets go, as a git diff does for one file.
_MAPPED_SECONDS = 0.03
# Well under the swap's seconds of retries: a refusal given at once.
_AT_ONCE_SECONDS = 0.5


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
        self.folder = Path(SPEC_FOLDERS.made(prefix="file-swap-"))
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

    # #217: a saved graph of hundreds of megabytes is written a part at a time, never held as one text.
    with context("written a piece at a time"):
        with before.each:
            FileSwap(self.file).write_through(lambda out: [out.write(piece) for piece in ("one", "\r\n", "two")])

        with it("should hold the pieces as they were written"):
            expect(self.file.read_bytes()).to(equal(b"one\r\ntwo"))

        with it("should leave nothing beside it"):
            expect([path.name for path in self.folder.iterdir()]).to(equal(["edited-graph.json"]))

    with context("whose write fails part way"):
        with before.each:
            def failing(out) -> None:
                out.write("half")
                raise ValueError("a part that cannot be written")

            try:
                FileSwap(self.file).write_through(failing)
            except ValueError:
                pass

        with it("should keep the file as it was"):
            expect(self.file.read_text(encoding="utf-8")).to(equal("before"))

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

    # Story UI spec "A delete the story map file refuses", 2026-12-13: a read-only story map refused each swap for the
    # whole five seconds, so the Story UI showed the deleted story again only after its test stopped waiting.
    with context("that is read-only"):
        with before.each:
            self.file.chmod(stat.S_IREAD)
            started = time.monotonic()
            try:
                FileSwap(self.file).write_text("after")
                self.refused = None
            except PermissionError as refused:
                self.refused = refused
            self.waited = time.monotonic() - started
            self.file.chmod(stat.S_IREAD | stat.S_IWRITE)

        with it("should refuse the write"):
            expect(self.refused).to(be_a(PermissionError))

        with it("should refuse it at once, since waiting never makes the file writable"):
            expect(self.waited).to(be_below(_AT_ONCE_SECONDS))

        with it("should keep the text it held"):
            expect(self.file.read_text(encoding="utf-8")).to(equal("before"))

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
