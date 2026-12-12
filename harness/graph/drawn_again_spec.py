"""A drawing drawn again from the model the graph holds, over the drawing as it is: what it draws before an edit, kept
with the change, a rename's cells given their new ids where a person placed them, and a removal's cells taken off,
every other cell as it was (cards b14c61cd51d9, 7d52fe62717c, 6c070de9e1fc, b3e79d76700a)."""

import tempfile
from pathlib import Path

from expects import contain, equal, expect
from mamba import before, context, description, it

from harness.graph.drawn_again import DrawnAgain, DrawnBefore
from harness.graph.file_texts import FileTexts
from harness.graph.spec_support import DrawingFormats, DrawnModel, GraphOfModel, PartDrawingFormats
from harness.markdown.format import Format

_DRAWIO = Format("drawio")


with description("a drawing whose formats say the parts it draws") as self:
    with before.each:
        self.root = Path(tempfile.mkdtemp())
        self.file, self.drawing = self.root / "model.md", self.root / "model.drawio"
        self.file.write_text("# Model\n", encoding="utf-8")
        self.formats = PartDrawingFormats()
        self.nodes = (("m/order", "Order"), ("m/order/total", "Total"), ("m/line", "Line"))
        self.graph = GraphOfModel(DrawnModel(*self.nodes))
        self.again = DrawnAgain(FileTexts(), self.drawing, _DRAWIO)
        self.again.drawn_from_graph(self.formats, self.graph, [self.file])

    with context("drawn again once the graph changed in nothing it draws"):
        with it("should render nothing"):
            self.graph.model = DrawnModel(*self.nodes)
            self.again.drawn_from_graph(self.formats, self.graph, [self.file])
            expect(self.formats.renders).to(equal(1))

    with context("drawn again once the graph holds another node"):
        with it("should draw that node"):
            self.graph.model = DrawnModel(*self.nodes, ("m/gift", "Gift"))
            self.again.drawn_from_graph(self.formats, self.graph, [self.file])
            expect(self.drawing.read_text(encoding="utf-8")).to(contain('id="n--gift"'))

    with context("drawn again once a person changed it by hand"):
        with it("should render the model over it"):
            self.drawing.write_text(self.drawing.read_text(encoding="utf-8").replace('value="Line"', 'value="Row"'), encoding="utf-8")
            DrawnAgain(FileTexts(), self.drawing, _DRAWIO).drawn_from_graph(self.formats, self.graph, [self.file])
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
        self.root = Path(tempfile.mkdtemp())
        self.file = self.root / "model.md"
        self.file.write_text("# Model\n", encoding="utf-8")
        self.drawing = self.root / "model.drawio"
        self.formats = DrawingFormats()
        self.texts = FileTexts()
        self.graph = GraphOfModel(DrawnModel(("m/order", "Order"), ("m/line", "Line")))
        self.again = DrawnAgain(self.texts, self.drawing, _DRAWIO)
        self.again.drawn_from_graph(self.formats, self.graph, [self.file])
        # A person's note beside the cells a render draws, which no node draws.
        text = self.drawing.read_text(encoding="utf-8").replace("</root>", '<mxCell id="note" value="ask Pat" vertex="1" parent="1"><mxGeometry x="900" y="40" width="80" height="40" as="geometry" /></mxCell></root>')
        self.drawing.write_text(text, encoding="utf-8")

    with context("before an edit of the node at m/order"):
        with it("should keep the drawing and the file it is beside, each from the project's folder"):
            before_edit = self.again.before(self.formats, self.graph, self.file, self.root, "m/order")
            expect((before_edit.drawing, before_edit.file)).to(equal(("model.drawio", "model.md")))

        with it("should keep each cell the render draws, keyed by the path of the node it draws"):
            before_edit = self.again.before(self.formats, self.graph, self.file, self.root, "m/order")
            expect(before_edit.drawn.keys).to(equal({"n--order": ("m/order", ""), "n--line": ("m/line", "")}))

        with it("should read back from what a change keeps as it was kept"):
            before_edit = self.again.before(self.formats, self.graph, self.file, self.root, "m/order")
            expect(DrawnBefore.from_said(before_edit.said())).to(equal(before_edit))

        with it("should keep, for a removal, only the cells drawn for the node"):
            before_edit = self.again.before(self.formats, self.graph, self.file, self.root, "m/order")
            expect(before_edit.of_its_node().ids).to(equal(("n--order",)))

    with context("that renames the node at m/order to m/purchase"):
        with before.each:
            self.kept = self.again.before(self.formats, self.graph, self.file, self.root, "m/order")
            self.graph.model = DrawnModel(("m/purchase", "Purchase"), ("m/line", "Line"))
            self.again.renamed(self.formats, self.graph, [self.file], self.kept, "m/purchase")
            self.text = self.drawing.read_text(encoding="utf-8")

        with it("should give the renamed node's cell its new id and name"):
            expect(self.text).to(contain('id="n--purchase"'))

        with it("should leave no cell of the old id"):
            expect('id="n--order"' in self.text).to(equal(False))

        with it("should keep the person's note"):
            expect(self.text).to(contain('id="note"'))

    with context("that renames the node at m/order to m/purchase, then is edited again with the graph changed in nothing since"):
        with before.each:
            kept = self.again.before(self.formats, self.graph, self.file, self.root, "m/order")
            self.graph.model = DrawnModel(("m/purchase", "Purchase"), ("m/line", "Line"))
            self.again.renamed(self.formats, self.graph, [self.file], kept, "m/purchase")
            renders = self.formats.renders
            self.next_edit = self.again.before(self.formats, self.graph, self.file, self.root, "m/purchase")
            self.renders_before = self.formats.renders - renders

        with it("should keep the cells the rename's render drew, keyed by their paths now"):
            expect(self.next_edit.drawn.keys).to(equal({"n--purchase": ("m/purchase", ""), "n--line": ("m/line", "")}))

        with it("should render nothing again for them"):
            expect(self.renders_before).to(equal(0))

    with context("that renames the node at m/order to m/purchase, then is edited again once the graph changed"):
        with before.each:
            kept = self.again.before(self.formats, self.graph, self.file, self.root, "m/order")
            self.graph.model = DrawnModel(("m/purchase", "Purchase"), ("m/line", "Line"))
            self.again.renamed(self.formats, self.graph, [self.file], kept, "m/purchase")
            self.graph.model = DrawnModel(("m/purchase", "Purchase"), ("m/total", "Total"))
            self.next_edit = self.again.before(self.formats, self.graph, self.file, self.root, "m/purchase")

        with it("should keep the cells the graph draws now"):
            expect(self.next_edit.drawn.keys).to(equal({"n--purchase": ("m/purchase", ""), "n--total": ("m/total", "")}))

    with context("that removes the node at m/order"):
        with before.each:
            self.kept = self.again.before(self.formats, self.graph, self.file, self.root, "m/order").of_its_node()
            renders = self.formats.renders
            self.graph.model = DrawnModel(("m/line", "Line"))
            self.again.taken_out(self.kept)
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
            expect(DrawnAgain(self.texts, self.drawing, _DRAWIO).drawn_from_graph(self.formats, GraphOfModel(None), [self.file])).to(equal(False))


# A rename draws only the part of the model that holds the renamed node when nothing else the drawing shows changed
# since its last render (card 2f5349326f11): each drawing comes out as a render of the whole model writes it.
with description("a drawing of a practice that says the parts its drawings show") as self:
    with before.each:
        self.root = Path(tempfile.mkdtemp())
        self.file = self.root / "model.md"
        self.file.write_text("# Model\n", encoding="utf-8")
        self.drawing = self.root / "model.drawio"

    def drawn_after(self, formats: DrawingFormats, after: DrawnModel, now: str, moved: bool = False) -> str:
        """The drawing formats leave once the node at m/order is renamed to now in the model after, drawn before with a
        person's note beside it, and the person moving Line's cell just before the rename when moved."""
        texts = FileTexts()
        graph = GraphOfModel(DrawnModel(("m/order", "Order"), ("m/order/total", "Total"), ("m/line", "Line")))
        self.drawing.unlink(missing_ok=True)
        again = DrawnAgain(texts, self.drawing, _DRAWIO)
        again.drawn_from_graph(formats, graph, [self.file])
        note = '<mxCell id="note" value="ask Pat" vertex="1" parent="1"><mxGeometry x="900" y="40" width="80" height="40" as="geometry" /></mxCell></root>'
        self.drawing.write_text(self.drawing.read_text(encoding="utf-8").replace("</root>", note), encoding="utf-8")
        # Drawn again over the note, so the drawing is as a render writes it.
        again.drawn_from_graph(formats, graph, [self.file])
        kept = again.before(formats, graph, self.file, self.root, "m/order")
        if moved:
            self.drawing.write_text(self.drawing.read_text(encoding="utf-8").replace('x="440"', 'x="700"'), encoding="utf-8")
        graph.model = after
        self.drawn_before = formats.nodes_drawn
        again.renamed(formats, graph, [self.file], kept, now)
        self.nodes_drawn = formats.nodes_drawn - self.drawn_before
        return self.drawing.read_text(encoding="utf-8")

    with context("that renames a node with a node under it"):
        with before.each:
            after = DrawnModel(("m/purchase", "Purchase"), ("m/purchase/total", "Total"), ("m/line", "Line"))
            self.whole = self.drawn_after(DrawingFormats(), after, "m/purchase")
            self.alone = self.drawn_after(PartDrawingFormats(), after, "m/purchase")

        with it("should render only the renamed node and the node under it"):
            expect(self.nodes_drawn).to(equal(2))

        with it("should write the drawing a render of the whole model writes"):
            expect(self.alone).to(equal(self.whole))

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

        with it("should render the whole model"):
            expect(self.nodes_drawn).to(equal(3))

        with it("should write the drawing a render of the whole model writes"):
            expect(self.alone).to(equal(self.whole))
