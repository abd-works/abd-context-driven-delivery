"""A drawing drawn again from the model the graph holds, over the drawing as it is: what it draws before an edit, kept
with the change, a rename's cells given their new ids where a person placed them, and a removal's cells taken off,
every other cell as it was (cards b14c61cd51d9, 7d52fe62717c, 6c070de9e1fc, b3e79d76700a)."""

import os
from contextlib import contextmanager
from pathlib import Path

from expects import contain, equal, expect, raise_error
from mamba import after, before, context, description, it

from harness.drawio.drawio import DrawioFile
from harness.graph.change_log import ChangeLog, NodeChange
from harness.graph.drawn_again import DrawnAgain, DrawnBefore
from harness.graph.drawn_ids import DrawnKeys
from harness.graph.drawn_mark import DrawnMark
from harness.graph.file_texts import FileChangedOutside
from harness.graph.render_stamps import RenderedBy, RenderStamps
from harness.graph.spec_support import DrawingFormats, DrawnModel, EditedGraphOfModel, GraphOfModel, HeldApartFormats, KeepingFormats, PartDrawingFormats
from harness.graph.writes_after_answer import WritesAfterAnswer
from harness.markdown.format import Format, SourceDocument
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_DRAWIO = Format("drawio")
# The document a drawing of the model was drawn from, as the Render action keeps it in the drawing.
_MODEL_DOCUMENT = SourceDocument(Format("markdown"), "# Model\n\nAn order holds lines.\n")
# What a cell's place across is written after in a drawing.
_ACROSS = '<mxGeometry x="'
# A box a person drew on a drawing, which no node draws.
_PERSON_CELL = '<mxCell id="person-note" value="ask Pat" vertex="1" parent="1"><mxGeometry x="900" y="40" width="80" height="40" as="geometry" /></mxCell>'


def _saved_by_hand(path: Path, text: str) -> None:
    """Write text to path with a modification time later than it had, as another editor's save leaves it."""
    stamp = os.stat(path).st_mtime_ns
    path.write_bytes(text.encode("utf-8"))
    os.utime(path, ns=(stamp + 1_000_000_000, stamp + 1_000_000_000))


# CDR 0006: a render format is read from disk only while it is written, so a person's layout is kept, then written,
# stamped and let go; the graph keeps no text and no render of it, only its stamp.
with description("a drawing the graph drew from its model") as self:
    with before.each:
        self.made = SPEC_FOLDERS.since()
        self.root = Path(SPEC_FOLDERS.made())
        self.file, self.drawing = self.root / "model.md", self.root / "model.drawio"
        self.file.write_text("# Model\n", encoding="utf-8")
        self.formats = DrawingFormats()
        self.graph = GraphOfModel(DrawnModel(("m/order", "Order"), ("m/line", "Line")))
        self.stamps = RenderStamps(clock=lambda: 2**62)
        DrawnAgain(self.stamps, self.drawing, _DRAWIO).drawn_from_graph(self.formats, self.graph, [self.file])

    with after.each:
        made = getattr(self, "made", None)
        if made is not None:
            made.remove()

    with it("should keep the stamp of what it wrote"):
        expect(self.stamps.changed_by_hand(self.drawing)).to(equal(False))

    with context("drawn again for an edit that says whose render the drawing is"):
        with before.each:
            graph = GraphOfModel(DrawnModel(("m/order", "Order"), ("m/line", "Line"), ("m/gift", "Gift")))
            DrawnAgain(self.stamps, self.drawing, _DRAWIO, RenderedBy("clean_engineering", "model")).drawn_from_graph(self.formats, graph, [self.file])

        with it("should keep on its stamp the practice and fidelity whose render it is"):
            expect(self.stamps.rendered_by("clean_engineering")).to(equal({self.drawing.resolve(): "model"}))

    # Card 61dc55ac7e6a: the Render action keeps in a drawing the document it was drawn from, and a node edit's draw,
    # rendered from the model the graph holds, which keeps none, took it off the story map's drawio and whiteboard.
    with context("that keeps the document it was drawn from, as the Render action writes it, drawn again for an edit"):
        with before.each:
            self.file.write_text(_MODEL_DOCUMENT.text, encoding="utf-8")
            kept = DrawioFile.from_text(self.drawing.read_text(encoding="utf-8"))
            kept.keep(_MODEL_DOCUMENT)
            self.drawing.write_text(kept.save(), encoding="utf-8")
            self.stamps.stamp(self.drawing, self.stamps.as_it_is(self.drawing))
            DrawnAgain(self.stamps, self.drawing, _DRAWIO).drawn_from_graph(self.formats, GraphOfModel(DrawnModel(("m/order", "Order"), ("m/line", "Line"), ("m/gift", "Gift"))), [self.file])

        with it("should keep that document"):
            expect(DrawioFile.from_text(self.drawing.read_text(encoding="utf-8")).kept_document).to(equal(_MODEL_DOCUMENT))

    with context("drawn again with the graph changed in nothing it draws"):
        with it("should render it again from the model, keeping no render of it"):
            DrawnAgain(self.stamps, self.drawing, _DRAWIO).drawn_from_graph(self.formats, self.graph, [self.file])
            expect(self.formats.renders).to(equal(2))

    # Card e2a3eca59432: a drawing drawn before tools marked their draws, brought back by git, read as a person's edit,
    # and the merge kept its old cards over the model's (apps-model.drawio, 16:11).
    with context("as a tool drew it before tools marked their draws, brought back by git"):
        with before.each:
            self.old = DrawnMark(self.drawing.read_text(encoding="utf-8")).unmarked
            _saved_by_hand(self.drawing, self.old)
            self.again = DrawnAgain(self.stamps, self.drawing, _DRAWIO)

        with it("should be taken for the tool's draw before an edit, while the model draws it as it is"):
            expect(self.again.claimed(self.formats, self.graph, [self.file])).to(equal(True))

        with it("should find no hand edit in it once taken"):
            self.again.claimed(self.formats, self.graph, [self.file])
            expect(self.stamps.changed_by_hand(self.drawing)).to(equal(False))

        with it("should mark it as a tool's draw of it once taken"):
            self.again.claimed(self.formats, self.graph, [self.file])
            expect(DrawnMark(self.drawing.read_text(encoding="utf-8")).is_drawn_by_a_tool).to(equal(True))

        with it("should draw the edit's model over it once taken"):
            self.again.claimed(self.formats, self.graph, [self.file])
            self.again.drawn_from_graph(self.formats, GraphOfModel(DrawnModel(("m/order", "Order"), ("m/line", "Line"), ("m/gift", "Gift"))), [self.file])
            expect(self.drawing.read_text(encoding="utf-8")).to(contain('value="Gift"'))

        with it("should not be taken while the model draws it otherwise"):
            graph = GraphOfModel(DrawnModel(("m/order", "Order"), ("m/line", "Line"), ("m/gift", "Gift")))
            expect(self.again.claimed(self.formats, graph, [self.file])).to(equal(False))

        with it("should be compared with the model once for the text it holds"):
            graph = GraphOfModel(DrawnModel(("m/order", "Order"), ("m/line", "Line"), ("m/gift", "Gift")))
            self.again.claimed(self.formats, graph, [self.file])
            renders = self.formats.renders
            self.again.claimed(self.formats, graph, [self.file])
            expect(self.formats.renders).to(equal(renders))

    # Card 31469da3fb10: git takes a drawing out with Windows line ends, and a draw of the model ends its lines in one.
    with context("as a tool drew it before tools marked their draws, taken out by git with Windows line ends"):
        with it("should be taken for the tool's draw before an edit, while the model draws it as it is"):
            old = DrawnMark(self.drawing.read_text(encoding="utf-8")).unmarked.replace("\r\n", "\n").replace("\n", "\r\n")
            _saved_by_hand(self.drawing, old)
            expect(DrawnAgain(self.stamps, self.drawing, _DRAWIO).claimed(self.formats, self.graph, [self.file])).to(equal(True))

    # Card 31469da3fb10: a drawing named in capitals is a drawing all the same.
    with context("named in capitals, drawn twice in a checkout that keeps what it last drew"):
        with before.each:
            self.capitals = self.root / "SHOP.DRAWIO"
            self.kept = RenderStamps(clock=lambda: 2**62, kept_in=lambda: self.root / ".sessions" / "main")
            DrawnAgain(self.kept, self.capitals, _DRAWIO).drawn_from_graph(self.formats, self.graph, [self.file])
            DrawnAgain(self.kept, self.capitals, _DRAWIO).drawn_from_graph(self.formats, GraphOfModel(DrawnModel(("m/order", "Order"), ("m/line", "Line"), ("m/gift", "Gift"))), [self.file])

        with it("should find no hand edit in it"):
            expect(self.kept.changed_by_hand(self.capitals)).to(equal(False))

        with it("should keep a box a person drew on it when drawn again"):
            _saved_by_hand(self.capitals, self.capitals.read_text(encoding="utf-8").replace("</root>", f"{_PERSON_CELL}</root>"))
            DrawnAgain(self.kept, self.capitals, _DRAWIO).drawn_from_graph(self.formats, self.graph, [self.file])
            expect(self.capitals.read_text(encoding="utf-8")).to(contain("person-note"))

    with context("that a person changed by hand, as draw.io saves it with no mark"):
        with it("should not be taken for the tool's draw"):
            _saved_by_hand(self.drawing, DrawnMark(self.drawing.read_text(encoding="utf-8")).unmarked.replace('value="Line"', 'value="Row"'))
            expect(DrawnAgain(self.stamps, self.drawing, _DRAWIO).claimed(self.formats, self.graph, [self.file])).to(equal(False))

    with context("that a person saved as no drawing can be read from"):
        with it("should not be taken for the tool's draw, leaving the edit to go on"):
            _saved_by_hand(self.drawing, "<mxfile><diagram")
            expect(DrawnAgain(self.stamps, self.drawing, _DRAWIO).claimed(self.formats, self.graph, [self.file])).to(equal(False))

    with context("that a tool drew with its mark, as it is"):
        with it("should render nothing to tell it is the tool's"):
            renders = self.formats.renders
            DrawnAgain(self.stamps, self.drawing, _DRAWIO).claimed(self.formats, self.graph, [self.file])
            expect(self.formats.renders).to(equal(renders))

    with context("that a person changed by hand"):
        with before.each:
            self.edited = self.drawing.read_text(encoding="utf-8").replace('value="Line"', 'value="Row"')
            _saved_by_hand(self.drawing, self.edited)

        with it("should refuse to draw over the hand edit"):
            again = DrawnAgain(self.stamps, self.drawing, _DRAWIO)
            expect(lambda: again.drawn_from_graph(self.formats, GraphOfModel(DrawnModel(("m/order", "Order"), ("m/line", "Line"), ("m/gift", "Gift"))), [self.file])).to(raise_error(FileChangedOutside))

        with it("should keep the hand edit after the refused draw"):
            try:
                DrawnAgain(self.stamps, self.drawing, _DRAWIO).drawn_from_graph(self.formats, self.graph, [self.file])
            except FileChangedOutside:
                pass
            expect(self.drawing.read_text(encoding="utf-8")).to(equal(self.edited))

        with it("should find the cells drawn before an edit on the drawing as it is, the hand edit included"):
            DrawnAgain(self.stamps, self.drawing, _DRAWIO).before(self.formats, self.graph, self.file, self.root, "m/order")
            expect(self.formats.drawn_onto[-1]).to(equal(self.edited))

        with context("then rendered again, as the Render action stamps it"):
            with before.each:
                self.stamps.stamp(self.drawing, self.stamps.as_it_is(self.drawing))
                DrawnAgain(self.stamps, self.drawing, _DRAWIO).drawn_from_graph(self.formats, GraphOfModel(DrawnModel(("m/order", "Order"), ("m/line", "Line"), ("m/gift", "Gift"))), [self.file])

            with it("should draw the model over it"):
                expect(self.drawing.read_text(encoding="utf-8")).to(contain('id="n--gift"'))


with description("a drawing whose formats say the parts it draws") as self:
    with before.each:
        self.made = SPEC_FOLDERS.since()
        self.root = Path(SPEC_FOLDERS.made())
        self.file, self.drawing = self.root / "model.md", self.root / "model.drawio"
        self.file.write_text("# Model\n", encoding="utf-8")
        self.formats = PartDrawingFormats()
        self.nodes = (("m/order", "Order"), ("m/order/total", "Total"), ("m/line", "Line"))
        self.graph = GraphOfModel(DrawnModel(*self.nodes))
        self.again = DrawnAgain(RenderStamps(), self.drawing, _DRAWIO)
        self.again.drawn_from_graph(self.formats, self.graph, [self.file])

    with after.each:
        made = getattr(self, "made", None)
        if made is not None:
            made.remove()

    with context("drawn again once the graph holds another node"):
        with it("should draw that node"):
            self.graph.model = DrawnModel(*self.nodes, ("m/gift", "Gift"))
            self.again.drawn_from_graph(self.formats, self.graph, [self.file])
            expect(self.drawing.read_text(encoding="utf-8")).to(contain('id="n--gift"'))

    with context("drawn again with the graph changed in nothing it shows"):
        with it("should render nothing, the drawing standing as a render writes it"):
            self.again.drawn_from_graph(self.formats, self.graph, [self.file])
            expect(self.formats.renders).to(equal(1))

    with context("changed by hand, then drawn again by a graph that never wrote it"):
        with it("should render the model over it"):
            self.drawing.write_text(self.drawing.read_text(encoding="utf-8").replace('value="Line"', 'value="Row"'), encoding="utf-8")
            DrawnAgain(RenderStamps(), self.drawing, _DRAWIO).drawn_from_graph(self.formats, self.graph, [self.file])
            expect(self.formats.renders).to(equal(2))

    with context("before the removal of the node at m/order"):
        with before.each:
            self.kept = self.again.before_removal(self.formats, self.graph, self.file, self.root, "m/order")

        with it("should keep the cells drawn for the node and the nodes under it alone"):
            expect(self.kept.drawn.keys).to(equal({"n--order": ("m/order", ""), "n--total": ("m/order/total", "")}))

        with it("should render that node and the nodes under it alone"):
            expect(self.formats.nodes_drawn).to(equal(5))

    with context("before the removal of a node another node has the name of"):
        with it("should render the whole model, which tells the two apart"):
            self.graph.model = DrawnModel(*self.nodes, ("m/gift/total", "Total"))
            self.again.before_removal(self.formats, self.graph, self.file, self.root, "m/order/total")
            expect(self.formats.nodes_drawn).to(equal(7))

    with context("before the removal of a node it draws no part for"):
        with it("should keep no cell"):
            expect(self.again.before_removal(self.formats, self.graph, self.file, self.root, "m/gift").ids).to(equal(()))


with description("a drawing drawn again from the model the graph holds") as self:
    with before.each:
        self.made = SPEC_FOLDERS.since()
        self.root = Path(SPEC_FOLDERS.made())
        self.file = self.root / "model.md"
        self.file.write_text("# Model\n", encoding="utf-8")
        self.drawing = self.root / "model.drawio"
        self.formats = DrawingFormats()
        self.stamps = RenderStamps()
        self.graph = GraphOfModel(DrawnModel(("m/order", "Order"), ("m/line", "Line")))
        self.again = DrawnAgain(self.stamps, self.drawing, _DRAWIO)
        self.again.drawn_from_graph(self.formats, self.graph, [self.file])
        # A person's note beside the cells a render draws, which no node draws, on a drawing rendered since.
        text = self.drawing.read_text(encoding="utf-8").replace("</root>", '<mxCell id="note" value="ask Pat" vertex="1" parent="1"><mxGeometry x="900" y="40" width="80" height="40" as="geometry" /></mxCell></root>')
        self.drawing.write_text(text, encoding="utf-8")
        self.stamps.stamp(self.drawing, self.stamps.as_it_is(self.drawing))

    with after.each:
        made = getattr(self, "made", None)
        if made is not None:
            made.remove()

    with context("before an edit of the node at m/order"):
        with it("should keep the drawing and the file it is beside, each from the project's folder"):
            before_edit = self.again.before(self.formats, self.graph, self.file, self.root, "m/order")
            expect((before_edit.drawing, before_edit.file)).to(equal(("model.drawio", "model.md")))

        with it("should keep each cell the render draws, keyed by the path of the node it draws"):
            before_edit = self.again.before(self.formats, self.graph, self.file, self.root, "m/order")
            expect(before_edit.drawn.keys).to(equal({"n--order": ("m/order", ""), "n--line": ("m/line", "")}))

        # Card 6c328cb97f39: drawn onto no drawing, a class diagram laid out every card and routed every arrow again,
        # 35 to 44 s for a class taken off tools-model.md, where drawn onto the drawing as it is it took 0.05 s.
        with it("should find the cells by drawing the model onto the drawing as it is, keeping what it holds"):
            self.graph.model = DrawnModel(("m/order", "Order"), ("m/line", "Line"))
            held = self.drawing.read_bytes().decode("utf-8")
            self.again.before(self.formats, self.graph, self.file, self.root, "m/order")
            expect(self.formats.drawn_onto[-1]).to(equal(held))

        with it("should read back from what a change keeps as it was kept"):
            before_edit = self.again.before(self.formats, self.graph, self.file, self.root, "m/order")
            expect(DrawnBefore.from_said(before_edit.said())).to(equal(before_edit))

        with it("should keep, for a removal, only the cells drawn for the node"):
            before_edit = self.again.before(self.formats, self.graph, self.file, self.root, "m/order")
            expect(before_edit.of_its_node().ids).to(equal(("n--order",)))

        with it("should keep, for a rename, only the cells drawn for the node and those drawn for no node"):
            before_edit = self.again.before(self.formats, self.graph, self.file, self.root, "m/order")
            expect(before_edit.of_its_edit().ids).to(equal(("0", "1", "n--order")))

        # Card 31d9b81ec20e: on a class diagram 44 arrows behind its model, the render before a rename routed every
        # missing arrow, 65 s, before the edit was answered; a render made only for its ids routes none.
        with it("should render the model only to say the ids it gives its cells"):
            self.again.before(self.formats, self.graph, self.file, self.root, "m/order")
            expect(self.formats.ids_only[-1]).to(equal(True))

    with context("that renames the node at m/order to m/purchase"):
        with before.each:
            self.kept = self.again.before(self.formats, self.graph, self.file, self.root, "m/order")
            self.graph.model = DrawnModel(("m/purchase", "Purchase"), ("m/line", "Line"))
            renders = len(self.formats.drawn_onto)
            self.again.renamed(self.formats, self.graph, [self.file], self.kept, "m/purchase")
            self.drawn_onto = self.formats.drawn_onto[renders:]
            self.ids_only = self.formats.ids_only[renders:]
            self.text = self.drawing.read_text(encoding="utf-8")

        with it("should give the renamed node's cell its new id and name"):
            expect(self.text).to(contain('id="n--purchase"'))

        # Card 4dbe24d09be7: drawn onto no drawing, a class diagram laid out every card and routed every arrow again,
        # 46 to 50 s for a class renamed on tools-model.md.
        with it("should draw the model onto the drawing as it is, never onto no drawing"):
            expect([onto for onto in self.drawn_onto if not onto.strip()]).to(equal([]))

        # Card 31d9b81ec20e: the render that finds the ids after the rename routed every arrow the drawing lacked, then
        # the render written routed them all again.
        with it("should find the ids after the rename by a render that only says them, then write the drawing from one that draws everything"):
            expect(self.ids_only).to(equal([True, False]))

        with it("should write the drawing from a render drawn onto it with the renamed node's cell under its new id"):
            expect('id="n--purchase"' in self.drawn_onto[-1] and 'id="n--order"' not in self.drawn_onto[-1]).to(equal(True))

        with it("should leave no cell of the old id"):
            expect('id="n--order"' in self.text).to(equal(False))

        with it("should keep the person's note"):
            expect(self.text).to(contain('id="note"'))

    with context("that renames the node at m/order to m/purchase, its change keeping only the cells of its node and those of no node"):
        with before.each:
            kept = self.again.before(self.formats, self.graph, self.file, self.root, "m/order")
            whole = self.drawing.read_text(encoding="utf-8")
            self.graph.model = DrawnModel(("m/purchase", "Purchase"), ("m/line", "Line"))
            self.again.renamed(self.formats, self.graph, [self.file], kept, "m/purchase")
            self.whole = self.drawing.read_text(encoding="utf-8")
            self.drawing.write_text(whole, encoding="utf-8")
            self.again = DrawnAgain(RenderStamps(), self.drawing, _DRAWIO)
            self.again.renamed(self.formats, self.graph, [self.file], kept.of_its_edit(), "m/purchase")
            self.text = self.drawing.read_text(encoding="utf-8")

        with it("should write the drawing a change keeping every cell writes"):
            expect(self.text).to(equal(self.whole))

    with context("that renames the node at m/order to m/purchase, then is edited again with the graph changed in nothing since"):
        with before.each:
            kept = self.again.before(self.formats, self.graph, self.file, self.root, "m/order")
            self.graph.model = DrawnModel(("m/purchase", "Purchase"), ("m/line", "Line"))
            self.again.renamed(self.formats, self.graph, [self.file], kept, "m/purchase")
            self.next_edit = self.again.before(self.formats, self.graph, self.file, self.root, "m/purchase")

        with it("should keep the cells the rename's render drew, keyed by their paths now"):
            expect(self.next_edit.drawn.keys).to(equal({"n--purchase": ("m/purchase", ""), "n--line": ("m/line", "")}))

    with context("that removes the node at m/order"):
        with before.each:
            self.kept = self.again.before(self.formats, self.graph, self.file, self.root, "m/order").of_its_node()
            renders = self.formats.renders
            self.graph.model = DrawnModel(("m/line", "Line"))
            self.again.taken_out(self.kept, [self.file])
            self.renders_after = self.formats.renders - renders
            self.text = self.drawing.read_text(encoding="utf-8")

        with it("should take off the node's cell"):
            expect('id="n--order"' in self.text).to(equal(False))

        with it("should keep every other cell, the person's note included"):
            expect(('id="n--line"' in self.text, 'id="note"' in self.text)).to(equal((True, True)))

        with it("should render nothing after the removal"):
            expect(self.renders_after).to(equal(0))

    with context("that removes the node at m/order/total, which the drawing draws inside Order's cell, with no cell of its own"):
        with before.each:
            self.graph.model = DrawnModel(("m/order", "Order · total"), ("m/line", "Line"))
            self.again.drawn_from_graph(self.formats, self.graph, [self.file])
            self.kept = self.again.before(self.formats, self.graph, self.file, self.root, "m/order/total")
            self.graph.model = DrawnModel(("m/order", "Order"), ("m/line", "Line"))
            self.again.removed(self.formats, self.graph, [self.file], self.kept)
            self.text = self.drawing.read_text(encoding="utf-8")

        with it("should say the drawing draws no cell of the node's own"):
            expect(self.kept.draws_its_node).to(equal(False))

        with it("should draw the cell that drew it again from the graph"):
            expect(self.text).to(contain('id="n--order" value="Order"'))

        with it("should keep every other cell, the person's note included"):
            expect(('id="n--line"' in self.text, 'id="note"' in self.text)).to(equal((True, True)))

    with context("with no model of the file on the graph"):
        with it("should draw nothing, and say so"):
            expect(DrawnAgain(self.stamps, self.drawing, _DRAWIO).drawn_from_graph(self.formats, GraphOfModel(None), [self.file])).to(equal(False))


# Card 7d05ab79fe6c: the UX map's render onto a drawing keeps each region, control and transition only the drawing
# holds, so a rename or a removal drawn onto the drawing as it is kept the old one beside the new.
with description("a drawing of a practice whose render onto a drawing keeps each cell only the drawing holds") as self:
    with before.each:
        self.made = SPEC_FOLDERS.since()
        self.root = Path(SPEC_FOLDERS.made())
        self.file = self.root / "model.md"
        self.file.write_text("# Model\n", encoding="utf-8")
        self.drawing = self.root / "model.drawio"
        self.formats = KeepingFormats()
        self.graph = GraphOfModel(DrawnModel(("m/order", "Order"), ("m/line", "Line")))
        self.again = DrawnAgain(RenderStamps(), self.drawing, _DRAWIO)
        self.again.drawn_from_graph(self.formats, self.graph, [self.file])

    with after.each:
        made = getattr(self, "made", None)
        if made is not None:
            made.remove()

    with context("that renames the node at m/order to m/purchase"):
        with before.each:
            kept = self.again.before(self.formats, self.graph, self.file, self.root, "m/order")
            self.graph.model = DrawnModel(("m/purchase", "Purchase"), ("m/line", "Line"))
            renders = len(self.formats.drawn_onto)
            self.again.renamed(self.formats, self.graph, [self.file], kept, "m/purchase")
            self.drawn_onto = self.formats.drawn_onto[renders:]
            self.text = self.drawing.read_text(encoding="utf-8")

        with it("should draw the renamed node under its new name"):
            expect(self.text).to(contain('value="Purchase"'))

        with it("should leave no cell under its old name"):
            expect('value="Order"' in self.text).to(equal(False))

        with it("should draw the model onto no drawing"):
            expect([onto for onto in self.drawn_onto if onto.strip()]).to(equal([]))

    with context("that removes the node at m/order/total, which the drawing draws inside Order's cell, with no cell of its own"):
        with before.each:
            self.graph.model = DrawnModel(("m/order", "Order · total"), ("m/line", "Line"))
            self.again.drawn_from_graph(self.formats, self.graph, [self.file])
            kept = self.again.before(self.formats, self.graph, self.file, self.root, "m/order/total")
            self.graph.model = DrawnModel(("m/order", "Order"), ("m/line", "Line"))
            self.again.removed(self.formats, self.graph, [self.file], kept)
            self.text = self.drawing.read_text(encoding="utf-8")

        with it("should leave no cell that still draws the removed node"):
            expect('value="Order · total"' in self.text).to(equal(False))


# A practice that says the parts its drawings show renders a rename onto no drawing, then writes it onto the drawing as
# it is: each drawing comes out as a render of the whole model onto it writes it.
with description("a drawing of a practice that says the parts its drawings show") as self:
    with before.each:
        self.made = SPEC_FOLDERS.since()
        self.root = Path(SPEC_FOLDERS.made())
        self.file = self.root / "model.md"
        self.file.write_text("# Model\n", encoding="utf-8")
        self.drawing = self.root / "model.drawio"

    with after.each:
        made = getattr(self, "made", None)
        if made is not None:
            made.remove()

    def drawn_after(self, formats: DrawingFormats, after: DrawnModel, now: str, moved: bool = False) -> str:
        """The drawing formats leave once the node at m/order is renamed to now in the model after, drawn before with a
        person's note beside it, and the person moving Line's cell just before the rename when moved."""
        stamps = RenderStamps()
        graph = GraphOfModel(DrawnModel(("m/order", "Order"), ("m/order/total", "Total"), ("m/line", "Line")))
        self.drawing.unlink(missing_ok=True)
        again = DrawnAgain(stamps, self.drawing, _DRAWIO)
        again.drawn_from_graph(formats, graph, [self.file])
        note = '<mxCell id="note" value="ask Pat" vertex="1" parent="1"><mxGeometry x="900" y="40" width="80" height="40" as="geometry" /></mxCell></root>'
        self.drawing.write_text(self.drawing.read_text(encoding="utf-8").replace("</root>", note), encoding="utf-8")
        stamps.stamp(self.drawing, stamps.as_it_is(self.drawing))
        # Drawn again over the note, so the drawing is as a render writes it.
        again.drawn_from_graph(formats, graph, [self.file])
        kept = again.before(formats, graph, self.file, self.root, "m/order")
        counted = formats.nodes_drawn
        if moved:
            self.drawing.write_text(self.drawing.read_text(encoding="utf-8").replace('x="440"', 'x="700"'), encoding="utf-8")
            stamps.stamp(self.drawing, stamps.as_it_is(self.drawing))
        graph.model = after
        again.renamed(formats, graph, [self.file], kept, now)
        # How many nodes the renders of the rename drew, once the drawing was found as it stood before it.
        self.drawn_by_rename = formats.nodes_drawn - counted
        return self.drawing.read_text(encoding="utf-8")

    with context("that renames a node with a node under it"):
        with before.each:
            after = DrawnModel(("m/purchase", "Purchase"), ("m/purchase/total", "Total"), ("m/line", "Line"))
            self.whole = self.drawn_after(DrawingFormats(), after, "m/purchase")
            self.alone = self.drawn_after(PartDrawingFormats(), after, "m/purchase")

        with it("should write the drawing a render of the whole model writes"):
            expect(self.alone).to(equal(self.whole))

        with it("should render only the renamed node and the node under it after the rename"):
            expect(self.drawn_by_rename).to(equal(2))

    with context("that renames a node a person moved the cells beside"):
        with before.each:
            after = DrawnModel(("m/purchase", "Purchase"), ("m/purchase/total", "Total"), ("m/line", "Line"))
            self.whole = self.drawn_after(DrawingFormats(), after, "m/purchase", moved=True)
            self.alone = self.drawn_after(PartDrawingFormats(), after, "m/purchase", moved=True)

        with it("should write the drawing a render of the whole model writes"):
            expect(self.alone).to(equal(self.whole))

    with context("that renames a node to a name a person's cell says"):
        with before.each:
            after = DrawnModel(("m/ask-pat", "ask Pat"), ("m/ask-pat/total", "Total"), ("m/line", "Line"))
            self.whole = self.drawn_after(DrawingFormats(), after, "m/ask-pat")
            self.alone = self.drawn_after(PartDrawingFormats(), after, "m/ask-pat")

        with it("should write the drawing a render of the whole model writes"):
            expect(self.alone).to(equal(self.whole))

    with context("that renames a node while another node changed as well"):
        with before.each:
            after = DrawnModel(("m/purchase", "Purchase"), ("m/purchase/total", "Total"), ("m/line", "Lines"))
            self.whole = self.drawn_after(DrawingFormats(), after, "m/purchase")
            self.alone = self.drawn_after(PartDrawingFormats(), after, "m/purchase")

        with it("should write the drawing a render of the whole model writes"):
            expect(self.alone).to(equal(self.whole))

        with it("should render the whole model, which draws the other change too"):
            expect(self.drawn_by_rename).to(equal(3))


class _EditsOfADrawing:
    """Edits of the model a drawing draws, each made as a node tool makes it, holding the Change Log's turn and the
    graph's reads, its drawing drawn after its answer on the thread that draws the drawings waiting (*WritesAfterAnswer*),
    which lets go of the graph while it renders the model apart from it."""

    def __init__(self, root: Path, *nodes: tuple[str, str]) -> None:
        self.root = root
        self.file, self.drawing = root / "model.md", root / "model.drawio"
        self.file.write_text("# Model\n", encoding="utf-8")
        self.formats = HeldApartFormats()
        self.stamps = RenderStamps()
        self.graph = EditedGraphOfModel(DrawnModel(*nodes))
        self.writes = WritesAfterAnswer(self.graph.changes)
        self._again().drawn_from_graph(self.formats, self.graph, [self.file])

    def renamed(self, was: str, now: str, *nodes: tuple[str, str]) -> None:
        """Rename the node at was to now, the graph then holding nodes, and leave its drawing to be drawn after."""
        with self._holding():
            before = self._again().before(self.formats, self.graph, self.file, self.root, was)
            self._logged(was, "rename", {"name": dict(nodes)[now]})
            self.graph.model = DrawnModel(*nodes)
        self._drawn_after(lambda: self._again().renamed(self.formats, self.graph, [self.file], before, now))

    def changed(self, *nodes: tuple[str, str]) -> None:
        """Make the graph hold nodes, as an edit no drawing of this file draws again would."""
        with self._holding():
            self._logged("m", "new_node", {"name": nodes[-1][1]})
            self.graph.model = DrawnModel(*nodes)

    def taken_before_drawn(self, *edits) -> None:
        """Make edits, each a call, holding the Change Log's turn until every one is taken, so the drawing of each waits
        for the turn until then, as a drawing thread that lost the race for the turn to the next edit does; then wait
        for every drawing."""
        turn = self.graph.changes.taking_turns
        turn.acquire()
        try:
            for edit in edits:
                edit()
        finally:
            turn.release()
        self.writes.write_waiting()

    def moved(self, cell: str, x: int) -> None:
        """Move cell to x, as a person does, and draw the drawing again over it, so it stands as a render wrote it. The
        drawing keeps the modification time it had, as a save within the clock tick of the last write leaves it: a move
        that kept the drawing's size, 240 to 900, was missed in the runs whose save fell in that tick (card
        2dcfb41d162f), so every run makes it there."""
        text = self.text
        at = text.index(f'id="{cell}"')
        geometry = text.index(_ACROSS, at) + len(_ACROSS)
        end = text.index('"', geometry)
        stamp = os.stat(self.drawing).st_mtime_ns
        self.drawing.write_text(text[:geometry] + str(x) + text[end:], encoding="utf-8")
        os.utime(self.drawing, ns=(stamp, stamp))
        self.stamps.stamp(self.drawing, self.stamps.as_it_is(self.drawing))
        self._again().drawn_from_graph(self.formats, self.graph, [self.file])

    def x_of(self, cell: str) -> str:
        """Where the drawing places cell, across."""
        text = self.text
        geometry = text.index(_ACROSS, text.index(f'id="{cell}"')) + len(_ACROSS)
        return text[geometry:text.index('"', geometry)]

    def removed(self, path: str, *nodes: tuple[str, str]) -> None:
        """Remove the node at path, the graph then holding nodes, and leave its drawing to be drawn after: its own cells
        taken off, or the cells that draw it drawn again when it has none (*PersistentNode* ``write_in``)."""
        with self._holding():
            before = self._again().before_removal(self.formats, self.graph, self.file, self.root, path)
            self._logged(path, "remove", {})
            self.graph.model = DrawnModel(*nodes)
        if before.draws_its_node:
            self._drawn_after(lambda: self._again().taken_out(before.of_its_node(), [self.file]))
        else:
            self._drawn_after(lambda: self._again().removed(self.formats, self.graph, [self.file], before))

    @property
    def text(self) -> str:
        return self.drawing.read_text(encoding="utf-8")

    def _drawn_after(self, draw) -> None:
        def drawn() -> None:
            with self._holding():
                draw()

        self.writes.add(drawn)

    def _again(self) -> DrawnAgain:
        return DrawnAgain(self.stamps, self.drawing, _DRAWIO)

    def _logged(self, path: str, operation: str, arguments: dict[str, str]) -> None:
        """Keep the edit of the node at path in the graph's Change Log, as a node tool keeps it before the graph takes it."""
        self.graph.changes.append(NodeChange("drawn-node", path, "model.md", operation, arguments))

    @contextmanager
    def _holding(self):
        """Hold the Change Log's turn, then the graph's reads, as an edit holds them (*GraphReads* ``unchanging``)."""
        turn, reads = self.graph.changes.taking_turns, self.graph.reads.changing
        turn.acquire()
        reads.take()
        try:
            yield
        finally:
            reads.release()
            turn.release()


# Card 549a3053d6cb: an edit's drawing is drawn after its answer, on a thread of its own that lets go of the graph while
# it renders, so the next edit is made meanwhile and finds the cells it changes on a drawing that has yet to draw the
# edit before it (card 31d9b81ec20e).
with description("a drawing edited again while the drawing of an earlier edit still renders after its answer") as self:
    with before.each:
        self.made = SPEC_FOLDERS.since()
        self.edits = _EditsOfADrawing(Path(SPEC_FOLDERS.made()), ("m/order", "Order"), ("m/line", "Line"))
        self.edits.formats.hold()
        self.edits.renamed("m/order", "m/purchase", ("m/purchase", "Purchase"), ("m/line", "Line"))
        self.edits.formats.rendering.wait(5.0)

    with after.each:
        self.edits.formats.let_render()
        made = getattr(self, "made", None)
        if made is not None:
            made.remove()

    with context("that renames the node the earlier edit renamed"):
        with before.each:
            self.edits.renamed("m/purchase", "m/sale", ("m/sale", "Sale"), ("m/line", "Line"))
            self.edits.formats.let_render()
            self.edits.writes.write_waiting()

        with it("should give the node's cell the id of its last name"):
            expect(self.edits.text).to(contain('id="n--sale"'))

        with it("should leave no cell of an earlier name"):
            expect(['id="n--order"' in self.edits.text, 'id="n--purchase"' in self.edits.text]).to(equal([False, False]))

        with it("should keep the cell of every other node"):
            expect(self.edits.text).to(contain('id="n--line"'))

    with context("that removes the node the earlier edit renamed"):
        with before.each:
            self.edits.removed("m/purchase", ("m/line", "Line"))
            self.edits.formats.let_render()
            self.edits.writes.write_waiting()

        with it("should leave no cell of the node, under any of its names"):
            expect(['id="n--order"' in self.edits.text, 'id="n--purchase"' in self.edits.text]).to(equal([False, False]))

        with it("should keep the cell of every other node"):
            expect(self.edits.text).to(contain('id="n--line"'))


# Card 10b7e773313b: the thread drawing a rename after its answer can lose the race for the Change Log's turn to the next
# edit, so it reads the graph once that edit is taken too, and pairs the cells it kept before the rename with the model
# as two edits left it.
with description("a drawing whose rename is drawn once the next edit is taken") as self:
    with before.each:
        self.made = SPEC_FOLDERS.since()
        self.edits = _EditsOfADrawing(Path(SPEC_FOLDERS.made()), ("m/order", "Order"), ("m/line", "Line"))
        self.edits.moved("n--order", 700)
        self.edits.moved("n--line", 900)

    with after.each:
        made = getattr(self, "made", None)
        if made is not None:
            made.remove()

    with context("that renames the node the rename renamed"):
        with before.each:
            self.edits.taken_before_drawn(lambda: self.edits.renamed("m/order", "m/purchase", ("m/purchase", "Purchase"), ("m/line", "Line")), lambda: self.edits.renamed("m/purchase", "m/sale", ("m/sale", "Sale"), ("m/line", "Line")))

        with it("should keep the node's cell where the person placed it"):
            expect(self.edits.x_of("n--sale")).to(equal("700"))

        with it("should leave no cell of an earlier name"):
            expect(['id="n--order"' in self.edits.text, 'id="n--purchase"' in self.edits.text]).to(equal([False, False]))

    with context("that renames another node to the name the rename took away"):
        with before.each:
            self.edits.taken_before_drawn(lambda: self.edits.renamed("m/order", "m/purchase", ("m/purchase", "Purchase"), ("m/line", "Line")), lambda: self.edits.renamed("m/line", "m/order", ("m/purchase", "Purchase"), ("m/order", "Order")))

        with it("should keep the renamed node's cell where the person placed it"):
            expect(self.edits.x_of("n--purchase")).to(equal("700"))

        with it("should keep the other node's cell where the person placed it"):
            expect(self.edits.x_of("n--order")).to(equal("900"))

        with it("should leave no cell of the other node's earlier name"):
            expect(self.edits.text).not_to(contain('id="n--line"'))

    with context("that removes the node the rename renamed"):
        with before.each:
            self.edits.taken_before_drawn(lambda: self.edits.renamed("m/order", "m/purchase", ("m/purchase", "Purchase"), ("m/line", "Line")), lambda: self.edits.removed("m/purchase", ("m/line", "Line")))

        with it("should leave no cell of the node, under any of its names"):
            expect(['id="n--order"' in self.edits.text, 'id="n--purchase"' in self.edits.text]).to(equal([False, False]))

        with it("should keep the other node's cell where the person placed it"):
            expect(self.edits.x_of("n--line")).to(equal("900"))


class _LogReadsCounted(ChangeLog):
    """A change log kept in memory that counts how many times its changes after a position are read."""

    def __init__(self) -> None:
        super().__init__(None)
        self.reads = 0

    def after(self, position: int) -> list[NodeChange]:
        self.reads += 1
        return super().after(position)


def _drawn_cells(count: int) -> DrawnKeys:
    """A drawing's cells for count classes of one model, each joined to the next by an arrow."""
    nodes = [f"m/class-{each}" for each in range(count)]
    keys = {f"n--class-{each}": (node, "class") for each, node in enumerate(nodes)}
    keys.update({f"a--class-{each}": (nodes[each], nodes[each + 1], "arrow") for each in range(count - 1)})
    return DrawnKeys(tuple(keys), keys)


# Card 3ef1344c8d83: each path part of each cell's key read the whole log again, hundreds of reads for a 44-arrow
# class diagram drawn after an edit's answer.
with description("the cells drawn before an edit, brought to the paths the graph holds now") as self:
    with before.each:
        self.log = _LogReadsCounted()

    with context("with a drawing of many cells and a rename kept since"):
        with before.each:
            self.log.append(NodeChange("cdd.Class", "m/class-0", "model.md", "rename", {"name": "Start"}))
            self.log.reads = 0
            DrawnBefore("model.drawio", "model.md", _drawn_cells(45), "m/class-0", 0).drawn_now(self.log, "m/start")

        with it("should read the changes kept since once"):
            expect(self.log.reads).to(equal(1))

    with context("with a rename of a node and a later removal of it kept since"):
        with before.each:
            self.log.append(NodeChange("cdd.Class", "m/class-0", "model.md", "rename", {"name": "Start"}))
            self.log.append(NodeChange("cdd.Class", "m/start", "model.md", "remove"))
            self.before_edit = DrawnBefore("model.drawio", "model.md", _drawn_cells(2), "m/class-0", 0)

        with it("should take off the node's cell and its arrow"):
            expect(self.before_edit.gone_now(self.log)).to(equal(("n--class-0", "a--class-0")))

        with it("should leave the paths of the cells taken off as they were drawn"):
            expect(self.before_edit.drawn_now(self.log, "m/start").keys["n--class-0"]).to(equal(("m/class-0", "class")))


# Card 76b4ee2bb43f: a node edit's draw kept the document the drawing kept, written by the last whole render, so the
# story map's drawing and board said what the story map said then, not what it says after the edit.
_MODEL_NOW = SourceDocument(Format("markdown"), "# Model\n\nAn order holds lines and gifts.\n")


def _kept_document(drawing: Path) -> SourceDocument | None:
    return DrawioFile.from_text(drawing.read_text(encoding="utf-8")).kept_document


with description("a drawing that keeps the document it was drawn from, the file changed since") as self:
    with before.each:
        self.made = SPEC_FOLDERS.since()
        self.root = Path(SPEC_FOLDERS.made())
        self.file, self.drawing = self.root / "model.md", self.root / "model.drawio"
        self.file.write_text(_MODEL_DOCUMENT.text, encoding="utf-8")
        self.stamps = RenderStamps()
        self.nodes = (("m/order", "Order"), ("m/line", "Line"))

    with after.each:
        made = getattr(self, "made", None)
        if made is not None:
            made.remove()

    def _drawn_keeping_its_document(self, formats) -> DrawnAgain:
        """The drawing drawn by formats, then given the document as the Render action keeps it, stamped so, and the file
        written over after it."""
        again = DrawnAgain(self.stamps, self.drawing, _DRAWIO)
        again.drawn_from_graph(formats, GraphOfModel(DrawnModel(*self.nodes)), [self.file])
        kept = DrawioFile.from_text(self.drawing.read_text(encoding="utf-8"))
        kept.keep(_MODEL_DOCUMENT)
        self.drawing.write_text(kept.save(), encoding="utf-8")
        self.stamps.stamp(self.drawing, self.stamps.as_it_is(self.drawing))
        if isinstance(formats, PartDrawingFormats):
            self.stamps.keep_parts(self.drawing, formats.drawn_parts(DrawnModel(*self.nodes)))
        self.file.write_text(_MODEL_NOW.text, encoding="utf-8")
        return again

    with context("drawn again for an edit that adds a node"):
        with it("should keep the document as the file holds it now"):
            self._drawn_keeping_its_document(DrawingFormats()).drawn_from_graph(DrawingFormats(), GraphOfModel(DrawnModel(*self.nodes, ("m/gift", "Gift"))), [self.file])
            expect(_kept_document(self.drawing)).to(equal(_MODEL_NOW))

    with context("drawn again for an edit that changes nothing it shows"):
        with before.each:
            self.formats = PartDrawingFormats()
            self._drawn_keeping_its_document(self.formats).drawn_from_graph(self.formats, GraphOfModel(DrawnModel(*self.nodes)), [self.file])

        with it("should keep the document as the file holds it now"):
            expect(_kept_document(self.drawing)).to(equal(_MODEL_NOW))

        with it("should render nothing"):
            expect(self.formats.renders).to(equal(1))

    with context("with a removal taken off it"):
        with it("should keep the document as the file holds it now"):
            formats = PartDrawingFormats()
            again = self._drawn_keeping_its_document(formats)
            removed = again.before_removal(formats, GraphOfModel(DrawnModel(*self.nodes)), self.file, self.root, "m/order")
            again.taken_out(removed, [self.file])
            expect(_kept_document(self.drawing)).to(equal(_MODEL_NOW))

    with context("with a removal that takes no cell off it"):
        with it("should keep the document as the file holds it now"):
            formats = PartDrawingFormats()
            again = self._drawn_keeping_its_document(formats)
            removed = again.before_removal(formats, GraphOfModel(DrawnModel(*self.nodes)), self.file, self.root, "m/ghost")
            again.taken_out(removed, [self.file])
            expect(_kept_document(self.drawing)).to(equal(_MODEL_NOW))

    with context("drawn again once the file it was drawn from is gone"):
        with it("should keep the document it kept"):
            again = self._drawn_keeping_its_document(DrawingFormats())
            self.file.unlink()
            again.drawn_from_graph(DrawingFormats(), GraphOfModel(DrawnModel(*self.nodes, ("m/gift", "Gift"))), [self.file])
            expect(_kept_document(self.drawing)).to(equal(_MODEL_DOCUMENT))
