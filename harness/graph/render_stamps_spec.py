"""All the graph keeps of a render-format file it wrote: a stamp of each write, never the file's text, so a person's edit
of the file is still refused rather than written over (CDR 0006)."""

import os
import shutil
import sys
from pathlib import Path

from expects import be_false, be_true, equal, expect, raise_error
from mamba import after, before, context, description, it

from harness.graph.file_texts import FileChangedOutside
from harness.graph.render_stamps import RenderStamps
from space.session.spec_support.spec_folders import SPEC_FOLDERS

# A clock a full second after any file's time, so no stamp a spec takes is unsure.
_LATE = lambda: 2**62  # noqa: E731
_DRAWN = '<mxfile><diagram id="d"><mxGraphModel><root><mxCell id="0"/></root></mxGraphModel></diagram></mxfile>\n'


def _saved_by_hand(path: Path, text: str) -> None:
    """Write text to path with a modification time later than it had, as another editor's save leaves it."""
    stamp = os.stat(path).st_mtime_ns
    path.write_bytes(text.encode("utf-8"))
    os.utime(path, ns=(stamp + 1_000_000_000, stamp + 1_000_000_000))


with description("a render-format file the graph wrote"):
    with before.each:
        self.root = Path(SPEC_FOLDERS.made())
        self.drawing = self.root / "model.drawio"
        self.stamps = RenderStamps(clock=_LATE)
        self.stamps.write(self.drawing, _DRAWN)

    with after.each:
        shutil.rmtree(self.root, ignore_errors=True)

    with it("should be written as given"):
        expect(self.drawing.read_text(encoding="utf-8")).to(equal(_DRAWN))

    with it("should tell the file written, which the graph then keeps in its manifest as it is"):
        told = []
        RenderStamps(told.append, clock=_LATE).write(self.drawing, _DRAWN)
        expect(told).to(equal([self.drawing.resolve()]))

    with it("should keep a stamp of about a hundred bytes, never the text written"):
        stamp = self.stamps.stamp(self.drawing, _DRAWN)
        expect(sys.getsizeof(stamp) + sys.getsizeof(stamp.written_hash) < 200).to(be_true)

    with it("should be read back from disk as it is"):
        expect(self.stamps.read(self.drawing)).to(equal(_DRAWN))

    with it("should say it holds no hand edit"):
        expect(self.stamps.changed_by_hand(self.drawing)).to(be_false)

    with context("that a person saved again with the same text"):
        with before.each:
            _saved_by_hand(self.drawing, _DRAWN)

        with it("should say it holds no hand edit"):
            expect(self.stamps.changed_by_hand(self.drawing)).to(be_false)

    with context("that a person changed by hand"):
        with before.each:
            _saved_by_hand(self.drawing, _DRAWN.replace('id="0"', 'id="moved"'))

        with it("should say it holds a hand edit"):
            expect(self.stamps.changed_by_hand(self.drawing)).to(be_true)

        with it("should refuse to be read for a write"):
            expect(lambda: self.stamps.read(self.drawing)).to(raise_error(FileChangedOutside))

        with it("should refuse a write over the hand edit"):
            expect(lambda: self.stamps.write(self.drawing, _DRAWN)).to(raise_error(FileChangedOutside))

        with it("should keep the hand edit after a refused write"):
            try:
                self.stamps.write(self.drawing, _DRAWN)
            except FileChangedOutside:
                pass
            expect(self.drawing.read_text(encoding="utf-8")).to(equal(_DRAWN.replace('id="0"', 'id="moved"')))

        with it("should still be read as it is, the hand edit included"):
            expect(self.stamps.as_it_is(self.drawing)).to(equal(_DRAWN.replace('id="0"', 'id="moved"')))

        with context("then taken as it is by a synch"):
            with before.each:
                self.taken = self.stamps.taken_as_they_are()

            with it("should name the file taken"):
                expect(self.taken).to(equal([self.drawing.resolve()]))

            with it("should be written over again"):
                self.stamps.write(self.drawing, _DRAWN)
                expect(self.drawing.read_text(encoding="utf-8")).to(equal(_DRAWN))

    with context("that a person changed by hand in the clock tick of the write, keeping its size and time"):
        with before.each:
            self.stamps = RenderStamps(clock=lambda: os.stat(self.drawing).st_mtime_ns)
            self.stamps.write(self.drawing, _DRAWN)
            stamp = os.stat(self.drawing).st_mtime_ns
            self.drawing.write_bytes(_DRAWN.replace('id="0"', 'id="9"').encode("utf-8"))
            os.utime(self.drawing, ns=(stamp, stamp))

        with it("should say it holds a hand edit, by the hash of what was written"):
            expect(self.stamps.changed_by_hand(self.drawing)).to(be_true)


with description("a render-format file the graph never wrote"):
    with before.each:
        self.root = Path(SPEC_FOLDERS.made())
        self.drawing = self.root / "drawn-by-hand.drawio"
        self.drawing.write_bytes(_DRAWN.encode("utf-8"))
        self.stamps = RenderStamps(clock=_LATE)

    with after.each:
        shutil.rmtree(self.root, ignore_errors=True)

    with it("should say it holds no hand edit, so it is drawn over as it is"):
        expect(self.stamps.changed_by_hand(self.drawing)).to(be_false)

    with it("should be read as it is"):
        expect(self.stamps.read(self.drawing)).to(equal(_DRAWN))

    with it("should read as empty when it is not there"):
        expect(self.stamps.read(self.root / "none.drawio")).to(equal(""))
