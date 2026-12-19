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


def _held_beside_a_failing_drawing(texts: FileTexts, drawn: Path, other: Path) -> None:
    """Hold the writes of texts while drawn is drawn by a drawing that fails and other is written."""
    with texts.held():
        texts.write_drawn(drawn, _failing_drawing)
        texts.write(other, ["Notes\r\n"])


def _failing_drawing() -> list[str]:
    raise LookupError("no such node")


def _put_back_after_written_now(texts: FileTexts, path: Path) -> None:
    """Have an edit write path while writes are held, the held writes then written now, as a batch's joined check has
    them written (``write_held``), which lets go of what they held before; then fail, and be put back from its own note
    of the file (card b5bb205ea342)."""
    with texts.held(), texts.noted() as noted:
        texts.write(path, ["# Map\r\n", "\r\n", "## Two\r\n"])
        texts.write_held()
        texts.put_back(path, noted.before[path.resolve()], [noted.wrote[path.resolve()]])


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

    with context("that an edit writes while its writes are held, written now, the edit then failing and put back"):
        with before.each:
            _put_back_after_written_now(self.texts, self.file)

        with it("should hold the text it had before the edit once the writes are no longer held"):
            expect(self.file.read_bytes()).to(equal(b"# Map\r\n\r\n## One\r\n"))

    with context("that is drawn again three times while its writes are held"):
        with before.each:
            self.drawn, self.wrote = [], []
            self.texts = FileTexts()
            self.held = self.texts.held(self.wrote.append)
            self.writes = self.held.__enter__()
            for heading in ("Two", "Three", "Four"):
                self.texts.write_drawn(self.file, lambda: self.drawn.append("drawn") or [f"## {heading}\r\n"])

        with after.each:
            self.held.__exit__(None, None, None)

        with it("should draw nothing yet, and leave the file as it was"):
            expect((self.drawn, self.file.read_bytes())).to(equal(([], b"# Map\r\n\r\n## One\r\n")))

        with it("should keep its text as it was before the drawing that waits"):
            expect(self.texts.kept(self.file)).to(equal(["# Map\r\n", "\r\n", "## One\r\n"]))

        with it("should tell each drawing as a write"):
            expect(self.wrote).to(equal([self.file.resolve()] * 3))

        with it("should draw it once for whoever asks for its text"):
            expect((self.texts.of(self.file), self.texts.of(self.file), self.drawn)).to(equal((["## Four\r\n"], ["## Four\r\n"], ["drawn"])))

        with it("should draw it once as the writes are no longer held"):
            self.held.__exit__(None, None, None)
            expect((self.file.read_bytes(), self.drawn, self.writes.written)).to(equal((b"## Four\r\n", ["drawn"], [self.file.resolve()])))

    with context("whose drawing fails as the writes are no longer held"):
        with before.each:
            self.other = self.root / "notes.md"
            self.texts = FileTexts()

        with it("should raise the failure, with every other file written and this one as it was"):
            expect(lambda: _held_beside_a_failing_drawing(self.texts, self.file, self.other)).to(raise_error(LookupError))
            expect((self.other.read_bytes(), self.file.read_bytes())).to(equal((b"Notes\r\n", b"# Map\r\n\r\n## One\r\n")))

    with context("that is drawn again while no writes are held"):
        with it("should be written at once"):
            FileTexts().write_drawn(self.file, lambda: ["## Two\r\n"])
            expect(self.file.read_bytes()).to(equal(b"## Two\r\n"))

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

    # Card c03d9fe96bb4: an epic renamed, its folder then put back by hand (a git checkout, a restore), then renamed again
    # was refused as a hand edit of the file at its new place, which held nothing: the text kept of it was the one the
    # first rename moved there, and the next map edit waited behind it until a synch, on the live dev lane in 2 of 3 runs.
    with context("that another hand takes away after it was kept, another file then moved to it"):
        with before.each:
            read_again = [True]
            self.texts = FileTexts(lambda path: read_again[0])
            self.texts.of(self.file)
            read_again[0] = False
            self.file.unlink()
            self.moved = self.root / "moved.md"
            self.moved.write_bytes(b"# Moved\n")
            self.texts.move(self.moved, self.file)

        with it("should write the file moved there"):
            expect(self.file.read_bytes()).to(equal(b"# Moved\n"))

        with it("should take the file away from where it was"):
            expect(self.moved.exists()).to(equal(False))

        with it("should keep the file moved there as its text"):
            expect(self.texts.of(self.file)).to(equal(["# Moved\n"]))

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

    # Card 34030b28e0a1: a member edit asks whether a code file changed by hand before it decides from the graph; a file
    # with a byte-order mark and CRLF endings, saved again unchanged, must not read as a hand edit.
    with context("that starts with a byte-order mark and ends its lines with CRLF, saved again unchanged since it was kept"):
        with before.each:
            self.file.write_bytes("\ufeffclass Ledger:\r\n    pass\r\n".encode("utf-8"))
            read_again = [True]
            self.texts = FileTexts(lambda path: read_again[0])
            self.texts.of(self.file)
            read_again[0] = False
            _touch_later(self.file, "\ufeffclass Ledger:\r\n    pass\r\n")

        with it("should not refuse an edit that decides from what the graph holds of it"):
            expect(lambda: self.texts.refused_if_changed_outside(self.file)).not_to(raise_error(FileChangedOutside))

    with context("that another hand changes and the graph then reads again"):
        with before.each:
            self.texts = FileTexts(lambda path: True)
            self.texts.of(self.file)
            _touch_later(self.file, "# Map\n\n## Changed\n")

        with it("should answer the file as the graph read it again"):
            expect(self.texts.of(self.file)).to(equal(["# Map\n", "\n", "## Changed\n"]))

    # Card c03d9fe96bb4: whether a UX map is kept as the graph's slice was told by decoding its 690 KB text for each of an
    # epic rename's relinks, 0.77 s (sample lock-c03d sample-epic-rename, FileTexts.kept < JsonRecordNode._in_slice).
    with context("asked a question of its text twice, the text unchanged"):
        with before.each:
            self.asked = []
            self.told = [self.texts.told_of(self.file, self.asked.append) for _ in range(2)]

        with it("should ask the question of the text once"):
            expect(self.asked).to(equal(["# Map\r\n\r\n## One\r\n"]))

        with context("then written, and asked again"):
            with before.each:
                self.texts.write(self.file, ["# Map\r\n", "\r\n", "## Two\r\n"])
                self.texts.told_of(self.file, self.asked.append)

            with it("should ask the question of the text it holds now"):
                expect(self.asked[-1]).to(equal("# Map\r\n\r\n## Two\r\n"))


def _refused(write) -> FileChangedOutside:
    """The hand edit write was refused for."""
    try:
        write()
    except FileChangedOutside as refused:
        return refused
    raise AssertionError("the write was not refused")
