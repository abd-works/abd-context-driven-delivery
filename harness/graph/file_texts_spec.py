"""The text of each file the graph's nodes are written in, kept once: read the first time it is asked for, read again
once the graph has read it again, and refused, as a hand edit, while it has not."""

import os
import shutil
from pathlib import Path

from expects import equal, expect, raise_error
from mamba import after, before, context, description, it

from harness.graph.file_texts import FileChangedOutside, FileTexts
from space.session.spec_support.spec_folders import SPEC_FOLDERS


def _touch_later(path: Path, text: str) -> None:
    """Write text to path with a modification time later than it had, as another editor's save leaves it."""
    stamp = os.stat(path).st_mtime_ns
    path.write_bytes(text.encode("utf-8"))
    os.utime(path, ns=(stamp + 1_000_000_000, stamp + 1_000_000_000))


def _changed_in_the_same_tick(path: Path, text: str) -> None:
    """Write text, the size the file had, to path with the modification time it had, as a save made within the clock
    tick of the last one leaves it, the file system's clock having not moved on (card 2dcfb41d162f)."""
    stamp = os.stat(path).st_mtime_ns
    path.write_bytes(text.encode("utf-8"))
    os.utime(path, ns=(stamp, stamp))


with description("the text a graph keeps of a file its nodes are written in"):
    with before.each:
        self.root = Path(SPEC_FOLDERS.made())
        self.file = self.root / "map.md"
        self.file.write_bytes(b"# Map\r\n\r\n## One\r\n")
        self.texts = FileTexts()

    with after.each:
        shutil.rmtree(self.root, ignore_errors=True)

    with it("should be the file's lines, each with its line ending"):
        expect(self.texts.of(self.file)).to(equal(["# Map\r\n", "\r\n", "## One\r\n"]))

    with it("should give a new line the file's line ending"):
        expect(self.texts.new_line(self.file)).to(equal("\r\n"))

    with it("should say a file it keeps no text of has not changed since"):
        expect(self.texts.changed_since_kept(self.file)).to(equal(False))

    with it("should hold no lines of a file that is not there"):
        expect(self.texts.of(self.root / "missing.md")).to(equal([]))

    with context("that is written"):
        with before.each:
            self.texts.of(self.file)
            self.texts.write(self.file, ["# Map\r\n", "\r\n", "## Two\r\n"])

        with it("should hold the file as it wrote it"):
            expect(self.texts.changed_since_kept(self.file)).to(equal(False))

        with it("should write the lines as the file, endings kept"):
            expect(self.file.read_bytes()).to(equal(b"# Map\r\n\r\n## Two\r\n"))

        with it("should keep what it wrote as the file's text"):
            expect(self.texts.of(self.file)).to(equal(["# Map\r\n", "\r\n", "## Two\r\n"]))

    with context("that is written twice while its writes are held"):
        with before.each:
            self.told, self.wrote = [], []
            self.texts = FileTexts(written=self.told.append)
            self.held = self.texts.held(self.wrote.append)
            self.writes = self.held.__enter__()
            self.texts.write(self.file, ["# Map\r\n", "\r\n", "## Two\r\n"])
            self.texts.write(self.file, ["# Map\r\n", "\r\n", "## Three\r\n"])

        with after.each:
            self.held.__exit__(None, None, None)

        with it("should leave the file as it was"):
            expect(self.file.read_bytes()).to(equal(b"# Map\r\n\r\n## One\r\n"))

        with it("should answer the lines last written as the file's text"):
            expect(self.texts.of(self.file)).to(equal(["# Map\r\n", "\r\n", "## Three\r\n"]))

        with it("should tell each write as it is made"):
            expect(self.wrote).to(equal([self.file.resolve(), self.file.resolve()]))

        with context("that are no longer held"):
            with before.each:
                self.held.__exit__(None, None, None)

            with it("should write the file as it last reads"):
                expect(self.file.read_bytes()).to(equal(b"# Map\r\n\r\n## Three\r\n"))

            with it("should write the file once"):
                expect(self.told).to(equal([self.file.resolve()]))

            with it("should answer the file written"):
                expect(self.writes.written).to(equal([self.file.resolve()]))

        with context("that are written now, as a read of the file from disk asks"):
            with before.each:
                self.texts.write_held()

            with it("should write the file as it last reads"):
                expect(self.file.read_bytes()).to(equal(b"# Map\r\n\r\n## Three\r\n"))

            with it("should hold a write made after"):
                self.texts.write(self.file, ["# Map\r\n", "\r\n", "## Four\r\n"])
                expect(self.file.read_bytes()).to(equal(b"# Map\r\n\r\n## Three\r\n"))

        with context("that end by a failure"):
            with before.each:
                self.held.__exit__(LookupError, LookupError("the next edit failed"), None)

            with it("should still write what was written before it"):
                expect(self.file.read_bytes()).to(equal(b"# Map\r\n\r\n## Three\r\n"))

    with context("that another hand changes while writes to it and to another file are held"):
        with before.each:
            self.other = self.root / "map.drawio"
            self.other.write_text("<mxfile/>\n", encoding="utf-8")
            self.texts = FileTexts()
            self.texts.of(self.file)
            self.texts.of(self.other)
            held = self.texts.held()
            self.writes = held.__enter__()
            self.texts.write(self.file, ["# Map\n", "\n", "## Two\n"])
            self.texts.write(self.other, ["<mxfile>Two</mxfile>\n"])
            _touch_later(self.file, "# Map\n\n## Changed\n")
            held.__exit__(None, None, None)

        with it("should leave the other hand's change in the file"):
            expect(self.file.read_text(encoding="utf-8")).to(equal("# Map\n\n## Changed\n"))

        with it("should answer the file refused, with the text it kept before the writes"):
            expect([(refused.path, refused.kept) for refused in self.writes.refused]).to(equal([(self.file.resolve(), ["# Map\r\n", "\r\n", "## One\r\n"])]))

        with it("should still write the other file"):
            expect(self.other.read_text(encoding="utf-8")).to(equal("<mxfile>Two</mxfile>\n"))

        with it("should answer only the other file as written"):
            expect(self.writes.written).to(equal([self.other.resolve()]))

    with context("that another hand changes after it was kept"):
        with before.each:
            read_again = [True]
            self.texts = FileTexts(lambda path: read_again[0])
            self.texts.of(self.file)
            read_again[0] = False
            _touch_later(self.file, "# Map\n\n## Changed\n")

        with it("should refuse to answer the old text as the file's"):
            expect(lambda: self.texts.of(self.file)).to(raise_error(FileChangedOutside))

        with it("should refuse a write of lines edited from the old text, naming the file"):
            expect(lambda: self.texts.write(self.file, ["# Map\n"])).to(raise_error(FileChangedOutside, f"{self.file.resolve()} changed by hand since it was read; the hand edit is kept and the file was not written"))

        with it("should carry the text kept and the text now"):
            refused = _refused(lambda: self.texts.write(self.file, ["# Map\n"]))
            expect((refused.kept, refused.now)).to(equal((["# Map\r\n", "\r\n", "## One\r\n"], ["# Map\n", "\n", "## Changed\n"])))

        with it("should say the file changed since it kept its text"):
            expect(self.texts.changed_since_kept(self.file)).to(equal(True))

        with it("should leave the other hand's change in the file"):
            _refused(lambda: self.texts.write(self.file, ["# Map\n"]))
            expect(self.file.read_text(encoding="utf-8")).to(equal("# Map\n\n## Changed\n"))

    # Card 2dcfb41d162f: a hand edit of the same size, saved within the clock tick the text was kept in, left the file's
    # time and size as they were kept, and its old text was answered as the file's.
    with context("that another hand changes, keeping its size, within the clock tick it was kept in"):
        with before.each:
            read_again = [True]
            saved = 1_700_000_000_000_000_000
            self.texts = FileTexts(lambda path: read_again[0], clock=lambda: saved + 1_000_000)
            os.utime(self.file, ns=(saved, saved))
            self.texts.of(self.file)
            read_again[0] = False
            _changed_in_the_same_tick(self.file, "# Map\r\n\r\n## Two\r\n")

        with it("should refuse to answer the old text as the file's"):
            expect(lambda: self.texts.of(self.file)).to(raise_error(FileChangedOutside))

        with it("should say the file changed since it kept its text"):
            expect(self.texts.changed_since_kept(self.file)).to(equal(True))

    # An ordinary save is dated by the clock, so a file dated after it is trusted and not read again on every call.
    with context("that is dated after the clock"):
        with before.each:
            later = 1_800_000_000_000_000_000
            self.texts = FileTexts(clock=lambda: later - 3_600_000_000_000)
            os.utime(self.file, ns=(later, later))
            self.texts.of(self.file)
            self.file.write_bytes(b"# Map\r\n\r\n## Two\r\n")
            os.utime(self.file, ns=(later, later))

        with it("should answer the text it kept, trusting the file's time"):
            expect(self.texts.of(self.file)).to(equal(["# Map\r\n", "\r\n", "## One\r\n"]))

    with context("that another hand writes again with the text it holds"):
        with before.each:
            read_again = [True]
            self.texts = FileTexts(lambda path: read_again[0])
            self.texts.of(self.file)
            read_again[0] = False
            _touch_later(self.file, "# Map\r\n\r\n## One\r\n")

        with it("should answer the text it kept as the file's"):
            expect(self.texts.of(self.file)).to(equal(["# Map\r\n", "\r\n", "## One\r\n"]))

        with it("should say the file holds the text it kept"):
            expect(self.texts.changed_since_kept(self.file)).to(equal(False))

        with it("should write lines edited from that text"):
            self.texts.write(self.file, ["# Map\n"])
            expect(self.file.read_text(encoding="utf-8")).to(equal("# Map\n"))

    with context("that another hand changes and the graph then reads again"):
        with before.each:
            self.texts = FileTexts(lambda path: True)
            self.texts.of(self.file)
            _touch_later(self.file, "# Map\n\n## Changed\n")

        with it("should answer the file as the graph read it again"):
            expect(self.texts.of(self.file)).to(equal(["# Map\n", "\n", "## Changed\n"]))


def _refused(write) -> FileChangedOutside:
    """The hand edit write was refused for."""
    try:
        write()
    except FileChangedOutside as refused:
        return refused
    raise AssertionError("the write was not refused")
