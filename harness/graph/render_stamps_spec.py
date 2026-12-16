"""All the graph keeps of a render-format file it wrote: a stamp of each write, never the file's text, so a person's edit
of the file is still refused rather than written over (CDR 0006)."""

import json
import os
import shutil
import sys
from pathlib import Path

from expects import be_false, be_none, be_true, contain, equal, expect, raise_error
from mamba import after, before, context, description, it

from harness.graph.drawings_last_drawn import LAST_DRAWN_FOLDER
from harness.graph.drawn_mark import DrawnMark
from harness.graph.file_texts import FileChangedOutside
from harness.graph.render_stamps import RenderedBy, RenderStamp, RenderStamps, RenderStampsUnreadable, SavedStamps
from harness.guidance.practice_formats import DrawnPart
from space.session.spec_support.spec_folders import SPEC_FOLDERS

# A clock a full second after any file's time, so no stamp a spec takes is unsure.
_LATE = lambda: 2**62  # noqa: E731
_DRAWN = '<mxfile><diagram id="d"><mxGraphModel><root><mxCell id="0"/></root></mxGraphModel></diagram></mxfile>\n'
# The drawing as a tool writes it, marked as its draw (*DrawnMark*).
_MARKED = DrawnMark(_DRAWN).marked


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
        expect(self.drawing.read_text(encoding="utf-8")).to(equal(_MARKED))

    with it("should tell the file written, which the graph then keeps in its manifest as it is"):
        told = []
        RenderStamps(told.append, clock=_LATE).write(self.drawing, _DRAWN)
        expect(told).to(equal([self.drawing.resolve()]))

    with it("should keep a stamp of about a hundred bytes, never the text written"):
        stamp = self.stamps.stamp(self.drawing, _DRAWN)
        expect(sys.getsizeof(stamp) + sys.getsizeof(stamp.written_hash) < 200).to(be_true)

    with it("should be read back from disk as it is"):
        expect(self.stamps.read(self.drawing)).to(equal(_MARKED))

    with it("should say it holds no hand edit"):
        expect(self.stamps.changed_by_hand(self.drawing)).to(be_false)

    with context("that a person saved again with the same text"):
        with before.each:
            _saved_by_hand(self.drawing, _MARKED)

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

        with context("then a synch run"):
            with it("should still refuse a write over the hand edit"):
                self.stamps.let_go_of_deleted()
                expect(lambda: self.stamps.write(self.drawing, _DRAWN)).to(raise_error(FileChangedOutside))

        with context("then rendered again, as the Render action stamps it"):
            with before.each:
                self.stamps.stamp(self.drawing, self.stamps.as_it_is(self.drawing))

            with it("should be written over again"):
                self.stamps.write(self.drawing, _DRAWN)
                expect(self.drawing.read_text(encoding="utf-8")).to(equal(_MARKED))

    with context("that a person changed by hand in the clock tick of the write, keeping its size and time"):
        with before.each:
            self.stamps = RenderStamps(clock=lambda: os.stat(self.drawing).st_mtime_ns)
            self.stamps.write(self.drawing, _DRAWN)
            stamp = os.stat(self.drawing).st_mtime_ns
            self.drawing.write_bytes(_DRAWN.replace('id="0"', 'id="9"').encode("utf-8"))
            os.utime(self.drawing, ns=(stamp, stamp))

        with it("should say it holds a hand edit, by the hash of what was written"):
            expect(self.stamps.changed_by_hand(self.drawing)).to(be_true)


with description("a render-format file a practice's render wrote"):
    with before.each:
        self.root = Path(SPEC_FOLDERS.made())
        self.drawing = self.root / "book-details.drawio"
        self.stamps = RenderStamps(clock=_LATE)
        self.stamps.write(self.drawing, _DRAWN, RenderedBy("ux", "mockup"))

    with after.each:
        shutil.rmtree(self.root, ignore_errors=True)

    with it("should be answered as that practice's, at the fidelity whose render wrote it"):
        expect(self.stamps.rendered_by("ux")).to(equal({self.drawing.resolve(): "mockup"}))

    with it("should be none of another practice's"):
        expect(self.stamps.rendered_by("stories")).to(equal({}))

    with context("that an edit drew it again without saying whose render it is"):
        with before.each:
            self.revision = self.stamps.revision
            self.stamps.write(self.drawing, _DRAWN.replace('id="0"', 'id="1"'))

        with it("should still be the render's that wrote it"):
            expect(self.stamps.rendered_by("ux")).to(equal({self.drawing.resolve(): "mockup"}))

        with it("should leave the stamps' revision as it was, so nobody asks whose it is again"):
            expect(self.stamps.revision).to(equal(self.revision))

    with context("that it is gone"):
        with before.each:
            self.drawing.unlink()

        with it("should be no practice's"):
            expect(self.stamps.rendered_by("ux")).to(equal({}))

    # One record for each drawing (card 264a2f807953): the stamp keeps a hash of the parts of the model the drawing draws,
    # so an edit that changes one part draws only that part.
    with context("that drew a model showing some parts"):
        with before.each:
            self.parts = (DrawnPart("sell-books", "Sell Books"), DrawnPart("sell-books/fill-cart", "Fill Cart"), DrawnPart("ship", "Ship"))
            self.stamps.keep_parts(self.drawing, self.parts)

        with it("should say it draws those parts while it holds what was written"):
            expect(self.stamps.draws(self.drawing, _DRAWN, self.parts)).to(be_true)

        with it("should say it draws no other parts"):
            expect(self.stamps.draws(self.drawing, _DRAWN, self.parts[:1])).to(be_false)

        with it("should say which one part at the top of the model differs, a story added under it"):
            expect(self.stamps.top_changed(self.drawing, _DRAWN, (*self.parts[:2], DrawnPart("sell-books/pay", "Pay"), self.parts[2]))).to(equal("sell-books"))

        with it("should say no part at the top differs when two do"):
            expect(self.stamps.top_changed(self.drawing, _DRAWN, (self.parts[0], DrawnPart("ship", "Ship It")))).to(equal(""))

        with it("should say no part at the top differs once a part at the top is added"):
            expect(self.stamps.top_changed(self.drawing, _DRAWN, (*self.parts, DrawnPart("learn", "Learn")))).to(equal(""))

        with it("should say no part at the top differs once its text is not what was written"):
            expect(self.stamps.top_changed(self.drawing, _DRAWN.replace('id="0"', 'id="1"'), (*self.parts[:2], DrawnPart("sell-books/pay", "Pay"), self.parts[2]))).to(equal(""))

        with it("should say it draws none once its text is not what was written"):
            expect(self.stamps.draws(self.drawing, _DRAWN.replace('id="0"', 'id="1"'), self.parts)).to(be_false)

        with context("then stamped again as it stands, as a removal that took nothing off it does"):
            with before.each:
                self.stamps.stamp(self.drawing, _DRAWN)

            with it("should say it still draws those parts"):
                expect(self.stamps.draws(self.drawing, _DRAWN, self.parts)).to(be_true)

        with context("then written again with a story taken off"):
            with before.each:
                tops = self.stamps.tops_without(self.drawing, "sell-books/fill-cart")
                self.stamps.write(self.drawing, _DRAWN.replace('id="0"', 'id="1"'))
                self.stamps.keep_tops(self.drawing, tops)

            with it("should say it draws no parts, which nobody rendered"):
                expect(self.stamps.draws(self.drawing, _DRAWN.replace('id="0"', 'id="1"'), (self.parts[0], self.parts[2]))).to(be_false)

            with it("should say the part at the top the story was under differs, every other part as it drew it"):
                expect(self.stamps.top_changed(self.drawing, _DRAWN.replace('id="0"', 'id="1"'), (self.parts[0], self.parts[2]))).to(equal("sell-books"))

        with context("then written again by a render that says no parts"):
            with before.each:
                self.stamps.write(self.drawing, _DRAWN.replace('id="0"', 'id="1"'))

            with it("should say it draws none, so the next edit draws it whole"):
                expect(self.stamps.draws(self.drawing, _DRAWN.replace('id="0"', 'id="1"'), self.parts)).to(be_false)

        with context("then let go of its parts"):
            with before.each:
                self.stamps.keep_parts(self.drawing, None)

            with it("should say it draws none"):
                expect(self.stamps.draws(self.drawing, _DRAWN, self.parts)).to(be_false)


# Card e2a3eca59432: a render keeps where a person moved a box and the boxes they drew themselves, but writes the model's
# words and colours over theirs, so only a change past the drawing's layout stops it.
_BOXED = ('<mxfile><diagram id="d"><mxGraphModel><root><mxCell id="0"/><mxCell id="1" parent="0"/>'
          '<mxCell id="cart" value="Cart" vertex="1" parent="1"><mxGeometry x="10" y="10" width="80" height="40" as="geometry"/></mxCell>'
          '</root></mxGraphModel></diagram></mxfile>\n')
_NOTE = '<mxCell id="note" value="Ask Dana" vertex="1" parent="1"><mxGeometry x="200" y="10" width="80" height="40" as="geometry"/></mxCell>'

with description("a render-format file the graph wrote, keeping the text it drew"):
    with before.each:
        self.root = Path(SPEC_FOLDERS.made())
        self.drawing = self.root / "cart.drawio"
        self.stamps = RenderStamps(clock=_LATE, kept_in=lambda: self.root / ".sessions" / "main")
        self.stamps.write(self.drawing, _BOXED)
        self.drawn = self.drawing.read_text(encoding="utf-8")

    with after.each:
        shutil.rmtree(self.root, ignore_errors=True)

    with it("should hold no change past its layout as drawn"):
        expect(self.stamps.changed_past_its_layout(self.drawing)).to(be_false)

    with context("that a person moved a box on"):
        with it("should hold no change past its layout"):
            _saved_by_hand(self.drawing, self.drawn.replace('x="10" y="10"', 'x="300" y="90"'))
            expect(self.stamps.changed_past_its_layout(self.drawing)).to(be_false)

    with context("that a person drew a box of their own on"):
        with it("should hold no change past its layout"):
            _saved_by_hand(self.drawing, self.drawn.replace("</root>", _NOTE + "</root>"))
            expect(self.stamps.changed_past_its_layout(self.drawing)).to(be_false)

    with context("that a person gave a box other words on"):
        with it("should hold a change past its layout"):
            _saved_by_hand(self.drawing, self.drawn.replace('value="Cart"', 'value="Basket"'))
            expect(self.stamps.changed_past_its_layout(self.drawing)).to(be_true)

    with context("that a person changed, the text it was drawn with no longer kept"):
        with it("should hold a change past its layout, since nothing tells it is not"):
            shutil.rmtree(self.root / ".sessions" / "main" / LAST_DRAWN_FOLDER)
            _saved_by_hand(self.drawing, self.drawn.replace('x="10" y="10"', 'x="300" y="90"'))
            expect(RenderStamps(clock=_LATE, kept_in=lambda: self.root / ".sessions" / "main").changed_past_its_layout(self.drawing)).to(be_true)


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

    with it("should be no practice's, without being read"):
        expect(self.stamps.rendered_by("ux")).to(equal({}))


# Card 264a2f807953: the stamps were held only in memory, so after a cdd server restart no UX drawing was listed at its
# fidelity until a render drew it again, and a drawing changed by hand while the server was down was written over.
with description("the stamps of a graph, kept with its saved graph and restored by the next server"):
    with before.each:
        self.root = Path(SPEC_FOLDERS.made())
        self.drawing = self.root / "ux" / "book-details.drawio"
        self.drawing.parent.mkdir(parents=True)
        self.stamps = RenderStamps(clock=_LATE)
        self.stamps.write(self.drawing, _DRAWN, RenderedBy("ux", "mockup"))
        self.parts = (DrawnPart("sell-books", "Sell Books"), DrawnPart("sell-books/fill-cart", "Fill Cart"), DrawnPart("ship", "Ship"))
        self.stamps.keep_parts(self.drawing, self.parts)
        self.kept = {path: RenderStamp.from_record(json.loads(json.dumps(stamp.record))) for path, stamp in self.stamps.kept().items()}

    with after.each:
        shutil.rmtree(self.root, ignore_errors=True)

    with it("should keep each stamp as it was, every field included, through its record"):
        expect(self.kept).to(equal(self.stamps.kept()))

    with it("should give a save the stamps it took, saying they are not all the graph's before any are restored"):
        expect(self.stamps.saved(self.root).whole).to(be_false)

    with it("should give a save nothing of a graph that has stamped nothing and restored nothing, as a graph built in this process, so it keeps the file's"):
        expect(RenderStamps(clock=_LATE).saved(self.root)).to(be_none)

    with context("restored by the next server"):
        with before.each:
            self.restored = RenderStamps(clock=_LATE)
            self.revision = self.restored.revision
            self.restored.restored(self.kept)

        with it("should list the drawing at the fidelity whose render stamped it"):
            expect(self.restored.rendered_by("ux")).to(equal({self.drawing.resolve(): "mockup"}))

        with it("should count a new revision, so a reader of rendered_by asks again"):
            expect(self.restored.revision).to(equal(self.revision + 1))

        with it("should give a save every stamp it holds, as all the graph's"):
            expect(self.restored.saved(self.root).whole).to(be_true)

        with it("should say the drawing holds no hand edit"):
            expect(self.restored.changed_by_hand(self.drawing)).to(be_false)

        with it("should say the drawing still draws the parts it drew"):
            expect(self.restored.draws(self.drawing, _DRAWN, self.parts)).to(be_true)

        with it("should say which one part at the top differs, as before the restart"):
            expect(self.restored.top_changed(self.drawing, _DRAWN, (*self.parts[:2], DrawnPart("sell-books/pay", "Pay"), self.parts[2]))).to(equal("sell-books"))

    with context("restored after the drawing was changed by hand while no server ran"):
        with before.each:
            _saved_by_hand(self.drawing, _DRAWN.replace('id="0"', 'id="moved"'))
            self.restored = RenderStamps(clock=_LATE)
            self.restored.restored(self.kept)

        with it("should say the drawing holds a hand edit"):
            expect(self.restored.changed_by_hand(self.drawing)).to(be_true)

        with it("should refuse a write over the hand edit"):
            expect(lambda: self.restored.write(self.drawing, _DRAWN)).to(raise_error(FileChangedOutside))

    with context("restored into stamps that already know what the graph wrote since"):
        with before.each:
            self.stamps.write(self.drawing, _DRAWN.replace('id="0"', 'id="1"'))
            self.stamps.restored(self.kept)

        with it("should keep the newer stamp, so the graph's own write is not refused as a hand edit"):
            expect(self.stamps.changed_by_hand(self.drawing)).to(be_false)

    # Card 24d58cf0409a: once any file was stamped, restoring took none of the saved stamps, so the next save dropped
    # every other drawing's stamp.
    with context("restored into stamps that stamped another drawing since"):
        with before.each:
            self.other = (self.root / "ux" / "cart.drawio").resolve()
            self.restored = RenderStamps(clock=_LATE)
            self.restored.write(self.other, _DRAWN, RenderedBy("ux", "mockup"))
            self.restored.restored(self.kept)

        with it("should list both drawings, the saved one by its saved stamp"):
            expect(self.restored.rendered_by("ux")).to(equal({self.drawing.resolve(): "mockup", self.other: "mockup"}))

    # Card 9fc3aeeed014: a graph read whole again under another graph key keeps the saved stamps still true of disk.
    with context("restored keeping only those still matching their drawing"):
        with context("with the drawing as the render left it"):
            with before.each:
                self.restored = RenderStamps(clock=_LATE)
                self.restored.restored_still_matching(self.kept)

            with it("should list the drawing at the fidelity whose render stamped it"):
                expect(self.restored.rendered_by("ux")).to(equal({self.drawing.resolve(): "mockup"}))

        with context("with the drawing changed by hand while no server ran"):
            with before.each:
                _saved_by_hand(self.drawing, _DRAWN.replace('id="0"', 'id="moved"'))
                self.restored = RenderStamps(clock=_LATE)
                self.restored.restored_still_matching(self.kept)

            with it("should keep no stamp of it"):
                expect(self.restored.rendered_by("ux")).to(equal({}))

    # Review of 7bc2dd9d8 (card 8ccf373dd0e5): a drawing let go because it was deleted had its stamp popped, which a save
    # that is not whole could not tell from one never taken, so the file's older stamp came back, and after a restart the
    # drawing made again was refused as a hand edit.
    with context("let go by a synch once the drawing was deleted, before any were restored"):
        with before.each:
            self.restored = RenderStamps(clock=_LATE)
            self.restored.write(self.drawing, _DRAWN, RenderedBy("ux", "mockup"))
            self.drawing.unlink()
            self.restored.let_go_of_deleted()

        with it("should give a save that keeps no stamp of it over the file's"):
            expect(self.restored.saved(self.root).over(SavedStamps(self.root.resolve(), self.kept)).stamps).to(equal({}))

        with context("then made again by a person and the saved stamps restored"):
            with before.each:
                self.drawing.write_text(_DRAWN.replace('id="0"', 'id="again"'), encoding="utf-8")
                self.restored.restored(self.kept)

            with it("should say the drawing holds no hand edit, its old stamp not taken back"):
                expect(self.restored.changed_by_hand(self.drawing)).to(be_false)

    with context("whose record is not one of a stamp"):
        with it("should refuse it, naming what it lacks"):
            expect(lambda: RenderStamp.from_record({"size": 3})).to(raise_error(RenderStampsUnreadable, contain("modified")))


# Card 24d58cf0409a: the stamps were kept in the manifest, so a save with none dropped them, and a graph that stamped a
# drawing before it restored the saved stamps saved its one stamp over every other drawing's.
with description("the stamps a save keeps, beside the graph's manifest"):
    with before.each:
        self.root = Path(SPEC_FOLDERS.made()).resolve()
        self.drawing = self.root / "ux" / "book-details.drawio"
        self.other = self.root / "ux" / "cart.drawio"
        self.stamp = RenderStamp(42, 1_700_000_000_000_000_000, b"\x01" * 16, False, RenderedBy("ux", "mockup"), b"\x02" * 16, (("sell-books", b"\x03" * 16),))
        self.newer = RenderStamp(43, 1_700_000_000_000_000_001, b"\x04" * 16, False, RenderedBy("ux", "mockup"))
        self.file = SavedStamps(self.root, {self.drawing: self.stamp, self.other: self.stamp})

    with after.each:
        shutil.rmtree(self.root, ignore_errors=True)

    with it("should name each drawing in its record from the project"):
        expect(list(self.file.record["drawings"])).to(equal(["ux/book-details.drawio", "ux/cart.drawio"]))

    with it("should read back each stamp as it was, by the drawing's whole path, through its record"):
        expect(SavedStamps.from_record(json.loads(json.dumps(self.file.record)))).to(equal(self.file))

    with it("should refuse by name a record whose stamps are not stamps"):
        expect(lambda: SavedStamps.from_record({"project": self.root.as_posix(), "drawings": {"ux/cart.drawio": {"size": 3}}})).to(raise_error(RenderStampsUnreadable))

    # Card 8ccf373dd0e5: a stamp's fields were cast, so the text "ab" was read as rendered by practice a at fidelity b and
    # the text "false" as unsure, and the refusal named the field but not the drawing.
    with context("read from a record whose stamp holds a field of the wrong type"):
        with before.each:
            self.record = self.file.record
            self.cart = self.record["drawings"]["ux/cart.drawio"]

        with it("should refuse a by that is text, naming it"):
            self.cart["by"] = "ab"
            expect(lambda: SavedStamps.from_record(self.record)).to(raise_error(RenderStampsUnreadable, contain("by")))

        with it("should refuse an unsure that is text, naming it"):
            self.cart["unsure"] = "false"
            expect(lambda: SavedStamps.from_record(self.record)).to(raise_error(RenderStampsUnreadable, contain("unsure")))

        with it("should refuse a size that is text, naming it"):
            self.cart["size"] = "42"
            expect(lambda: SavedStamps.from_record(self.record)).to(raise_error(RenderStampsUnreadable, contain("size")))

        with it("should refuse a modified time that is true or false, naming it"):
            self.cart["modified"] = True
            expect(lambda: SavedStamps.from_record(self.record)).to(raise_error(RenderStampsUnreadable, contain("modified")))

        with it("should refuse a written hash that is not hex, naming it"):
            self.cart["written"] = 7
            expect(lambda: SavedStamps.from_record(self.record)).to(raise_error(RenderStampsUnreadable, contain("written")))

        with it("should refuse tops that are not pairs of a path and a hash, naming them"):
            self.cart["tops"] = ["sell-books"]
            expect(lambda: SavedStamps.from_record(self.record)).to(raise_error(RenderStampsUnreadable, contain("tops")))

        with it("should name the drawing whose stamp it refuses by its whole path"):
            self.cart["by"] = "ab"
            expect(lambda: SavedStamps.from_record(self.record)).to(raise_error(RenderStampsUnreadable, contain((self.root / "ux" / "cart.drawio").as_posix())))

    with context("taken by a graph before it restored any"):
        with it("should keep the file's stamp of each drawing the graph has not stamped, and its own of the rest"):
            expect(SavedStamps(self.root, {self.other: self.newer}, whole=False).over(self.file).stamps).to(equal({self.drawing: self.stamp, self.other: self.newer}))

        with it("should be all the stamps the file then holds"):
            expect(SavedStamps(self.root, {self.other: self.newer}, whole=False).over(self.file).whole).to(be_true)

        with it("should be its own over a file that holds none"):
            expect(SavedStamps(self.root, {self.other: self.newer}, whole=False).over(None).stamps).to(equal({self.other: self.newer}))

    with context("that are every stamp the graph keeps, once it restored the saved ones"):
        with it("should be written as they are, so a stamp the graph let go stays gone"):
            expect(SavedStamps(self.root, {self.other: self.newer}).over(self.file).stamps).to(equal({self.other: self.newer}))
