"""A whole file written by staging its text beside it and swapping it in (``FileSwap.write_text``): Windows refuses to
open a file to write it while a process maps it into memory, as ``git diff`` maps each tracked file it reads, with
``OSError [Errno 22] Invalid argument``; the swap waits that out instead (card ff092ef022bc)."""

import mmap
import os
import shutil
import stat
import threading
import time
from pathlib import Path
from unittest.mock import patch

from expects import be_a, be_below, equal, expect, raise_error
from mamba import after, before, context, description, it

from harness.process import file_swap
from harness.process.file_swap import STAGED_SUFFIX, FileSwap, take_away
from space.session.spec_support.spec_folders import SPEC_FOLDERS

# A process id no process has, as the id a staged file left by an ended cdd server names.
_ENDED_PROCESS = 999_999_996
# When an ended process staged its text: 2001, before any process running now started.
_LONG_AGO = 978_307_260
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

        with it("should name the file it was asked to write, not the text staged beside it"):
            expect([self.refused.filename, STAGED_SUFFIX in str(self.refused)]).to(equal([str(self.file), False]))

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

        # Only Windows keeps a file from being replaced while it is mapped; Unix renames over it, so there is nothing to
        # wait out and the write goes through.
        if os.name == "nt":
            with it("should refuse the write"):
                expect(self.refused).to(be_a(PermissionError))

            with it("should keep the text it held"):
                expect(self.file.read_text(encoding="utf-8")).to(equal("before"))
        else:
            with it("should write it, since Unix replaces a mapped file"):
                expect(self.refused).to(equal(None))

            with it("should hold the new text"):
                expect(self.file.read_text(encoding="utf-8")).to(equal("after"))

        with it("should leave nothing beside it"):
            expect([path.name for path in self.folder.iterdir()]).to(equal(["edited-graph.json"]))

    # Card 56f470430db5: a queue save was refused while another call read prompt-queue.json, since Python opens a file
    # without delete sharing, and even a reader that shares delete keeps os.replace out; robots read it all the time.
    with context("that a reader holds open through the swap's own read"):
        with before.each:
            reader = FileSwap(self.file).opened_to_read()
            try:
                FileSwap(self.file, seconds=_MAPPED_SECONDS).write_text("after")
                self.refused = None
            except PermissionError as refused:
                self.refused = refused
            finally:
                self.read = reader.read()
                reader.close()

        with it("should swap the text in without waiting for the reader"):
            expect(self.refused).to(equal(None))

        with it("should hold the new text"):
            expect(self.file.read_text(encoding="utf-8")).to(equal("after"))

        with it("should leave the reader the text it opened"):
            expect(self.read).to(equal(b"before"))

        with it("should leave nothing beside it"):
            expect([path.name for path in self.folder.iterdir()]).to(equal(["edited-graph.json"]))

    with context("read by the swap's own read"):
        with it("should answer its bytes"):
            expect(FileSwap(self.file).read_bytes()).to(equal(b"before"))

    # Card 56f470430db5: a cdd server stopped from outside while it swapped a file in leaves its staged text beside it,
    # as prompt-queue.json.19336.39300.tmp and chat.json.40188.51464.tmp were left in the chats folder.
    with context("beside staged text an ended process left"):
        with before.each:
            self.left = self.folder / f"edited-graph.json.{_ENDED_PROCESS}.1{STAGED_SUFFIX}"
            self.left.write_text("half", encoding="utf-8")
            self.own = self.folder / f"edited-graph.json.{os.getpid()}.1{STAGED_SUFFIX}"
            self.own.write_text("being written", encoding="utf-8")
            self.earlier = self.folder / f"edited-graph.json.{os.getpid()}.2{STAGED_SUFFIX}"
            self.earlier.write_text("half", encoding="utf-8")
            os.utime(self.earlier, (_LONG_AGO, _LONG_AGO))
            self.other = self.folder / f"other.json.{_ENDED_PROCESS}.1{STAGED_SUFFIX}"
            self.other.write_text("another file's", encoding="utf-8")
            FileSwap(self.file).write_text("after")

        with it("should take away the staged text of the ended process"):
            expect(self.left.exists()).to(equal(False))

        with it("should take away the staged text of an ended process whose id the system gave to one running now"):
            expect(self.earlier.exists()).to(equal(False))

        with it("should keep the staged text of a process still running, which may be swapping it in"):
            expect(self.own.exists()).to(equal(True))

        with it("should keep the staged text of another file"):
            expect(self.other.exists()).to(equal(True))

    with context("beside an ended process's staged text that another program holds open"):
        with before.each:
            self.left = self.folder / f"edited-graph.json.{_ENDED_PROCESS}.1{STAGED_SUFFIX}"
            self.left.write_text("half", encoding="utf-8")
            with patch.object(Path, "unlink", side_effect=PermissionError(13, "held open")):
                FileSwap(self.file).write_text("after")

        with it("should hold the new text, the staged one left"):
            expect([self.file.read_text(encoding="utf-8"), self.left.exists()]).to(equal(["after", True]))

    # Card 54c25a8ad980: Windows answers an open made the moment a rename with POSIX semantics puts the new file in
    # the target's place as if the target were not there (about 3 opens in 100 while another thread swaps it in again
    # and again), though the target never stops being there; a queue read then failed as unreadable.
    with context("that a reader opens the moment a swap takes its place"):
        with before.each:
            FileSwap(self.file).write_text("after")
            opens = iter([FileNotFoundError(2, "The system cannot find the file specified", str(self.file))])

            def not_found_once(path, access):
                failure = next(opens, None)
                if failure is not None:
                    raise failure
                return opened(path, access)

            opened = file_swap._windows_handle
            with patch("harness.process.file_swap._windows_handle", side_effect=not_found_once):
                self.read = FileSwap(self.file).read_bytes()

        with it("should open it once the swap is done and read the new text"):
            expect(self.read).to(equal(b"after"))

    with context("that is taken away before a reader opens it"):
        with before.each:
            self.file.unlink()
            began = time.monotonic()
            try:
                FileSwap(self.file).read_bytes()
                self.refused = None
            except FileNotFoundError as refused:
                self.refused = refused
            self.seconds = time.monotonic() - began

        with it("should refuse the reader at once, naming the file"):
            expect((self.refused.filename, self.seconds < _AT_ONCE_SECONDS)).to(equal((str(self.file), True)))


with description("a file taken away") as self:
    with before.each:
        self.folder = Path(SPEC_FOLDERS.made(prefix="file-swap-"))
        self.file = self.folder / "order.py"
        self.file.write_text("class Order:\n", encoding="utf-8")

    with after.each:
        shutil.rmtree(self.folder, ignore_errors=True)

    with it("should be gone from its folder"):
        take_away(self.file)
        expect(self.file.exists()).to(equal(False))

    with it("should be nothing to do when it is not there"):
        take_away(self.folder / "gone.py")
        expect([path.name for path in self.folder.iterdir()]).to(equal(["order.py"]))

    # Windows refuses to delete a file another program has open, as a virus scanner has for a moment after a write.
    with it("should be gone once a program that held it for a moment lets go"):
        _MappedFile(self.file, _MAPPED_SECONDS)
        take_away(self.file)
        expect(self.file.exists()).to(equal(False))

    with it("should be refused, and left there, when a program never lets go"):
        held = _MappedFile(self.file, None)
        try:
            if os.name == "nt":
                expect(lambda: take_away(self.file, seconds=0)).to(raise_error(PermissionError))
                expect(self.file.exists()).to(equal(True))
        finally:
            held.let_go()
