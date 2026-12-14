"""A drawing drawn again from the model the graph holds, over the drawing as it is: what it draws before an edit, kept
with the change, a rename's cells given their new ids where a person placed them, and a removal's cells taken off,
every other cell as it was (cards b14c61cd51d9, 7d52fe62717c, 6c070de9e1fc, b3e79d76700a)."""

import os
from contextlib import contextmanager
from pathlib import Path

from expects import contain, equal, expect
from mamba import after, before, context, description, it

from harness.graph.change_log import ChangeLog, NodeChange
from harness.graph.drawn_again import DrawnAgain, DrawnBefore, renders_kept
from harness.graph.drawn_ids import DrawnIds, DrawnKeys
from harness.graph.file_texts import FileTexts
from harness.graph.spec_support import DrawingFormats, DrawnModel, EditedGraphOfModel, GraphOfModel, HeldApartFormats, KeepingFormats, PartDrawingFormats
from harness.graph.writes_after_answer import WritesAfterAnswer
from harness.markdown.format import Format
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_DRAWIO = Format("drawio")
# What a cell's place across is written after in a drawing.
_ACROSS = '<mxGeometry x="'


with description("a drawing whose formats say the parts it draws") as self:
    with before.each:
        self.root = Path(SPEC_FOLDERS.made())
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
        self.root = Path(SPEC_FOLDERS.made())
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

    with context("drawn again over the person's note, then edited once the graph holds another node"):
        with before.each:
            self.again.drawn_from_graph(self.formats, self.graph, [self.file])
            renders = self.formats.renders
            self.graph.model = DrawnModel(("m/order", "Order"), ("m/line", "Line"), ("m/gift", "Gift"))
            self.next_edit = self.again.before(self.formats, self.graph, self.file, self.root, "m/order")
            self.renders_before = self.formats.renders - renders

        with it("should keep the cells the drawing holds, as the render that wrote it drew them"):
            expect(self.next_edit.drawn.keys).to(equal({"n--order": ("m/order", ""), "n--line": ("m/line", "")}))

        with it("should render nothing to find them"):
            expect(self.renders_before).to(equal(0))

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
            self.texts = FileTexts()
            self.again = DrawnAgain(self.texts, self.drawing, _DRAWIO)
            self.again.renamed(self.formats, self.graph, [self.file], kept.of_its_edit(), "m/purchase")
            self.text = self.drawing.read_text(encoding="utf-8")

        with it("should write the drawing a change keeping every cell writes"):
            expect(self.text).to(equal(self.whole))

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

        # Card 31d9b81ec20e: the cells the drawing holds are those the rename's render wrote, while the drawing is as it
        # wrote it, whatever the graph took since; a render of the graph now finds cells the drawing does not hold yet.
        with it("should keep the cells the drawing holds, as the rename's render wrote them"):
            expect(self.next_edit.drawn.keys).to(equal({"n--purchase": ("m/purchase", ""), "n--line": ("m/line", "")}))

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


# Card 7d05ab79fe6c: the UX map's render onto a drawing keeps each region, control and transition only the drawing
# holds, so a rename or a removal drawn onto the drawing as it is kept the old one beside the new.
with description("a drawing of a practice whose render onto a drawing keeps each cell only the drawing holds") as self:
    with before.each:
        self.root = Path(SPEC_FOLDERS.made())
        self.file = self.root / "model.md"
        self.file.write_text("# Model\n", encoding="utf-8")
        self.drawing = self.root / "model.drawio"
        self.formats = KeepingFormats()
        self.graph = GraphOfModel(DrawnModel(("m/order", "Order"), ("m/line", "Line")))
        self.again = DrawnAgain(FileTexts(), self.drawing, _DRAWIO)
        self.again.drawn_from_graph(self.formats, self.graph, [self.file])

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


# A rename draws only the part of the model that holds the renamed node when nothing else the drawing shows changed
# since its last render (card 2f5349326f11): each drawing comes out as a render of the whole model writes it.
with description("a drawing of a practice that says the parts its drawings show") as self:
    with before.each:
        self.root = Path(SPEC_FOLDERS.made())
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


with description("a drawing of a practice that draws a part at the top of its model alone") as self:
    with before.each:
        self.root = Path(SPEC_FOLDERS.made())
        self.file = self.root / "model.md"
        self.file.write_text("# Model\n", encoding="utf-8")
        self.drawing = self.root / "model.drawio"

    def drawn_after(self, formats: DrawingFormats, *models: DrawnModel | str) -> str:
        """The drawing formats leave once the model the graph holds becomes each of models in turn, each drawn again
        over the drawing, or once the node at each path of them is taken off it, drawn first from a model of two parts at its top, a and b, with a person's note beside it,
        Total's cell moved by the person, and b's cells moved right, leaving room for a's to grow."""
        texts = FileTexts()
        graph = GraphOfModel(DrawnModel(("a", "Order"), ("a/x", "Total"), ("b", "Line"), ("b/y", "Price")))
        self.drawing.unlink(missing_ok=True)
        again = DrawnAgain(texts, self.drawing, _DRAWIO)
        again.drawn_from_graph(formats, graph, [self.file])
        note = '<mxCell id="note" value="ask Pat" vertex="1" parent="1"><mxGeometry x="900" y="40" width="80" height="40" as="geometry" /></mxCell></root>'
        self.drawing.write_text(self.drawing.read_text(encoding="utf-8").replace("</root>", note).replace('x="240"', 'x="250"').replace('x="440"', 'x="1040"').replace('x="640"', 'x="1240"'), encoding="utf-8")
        # Drawn again over the note, so the drawing is as a render writes it.
        again.drawn_from_graph(formats, graph, [self.file])
        self.drawn_before = formats.nodes_drawn
        for model in models:
            if isinstance(model, str):
                removed = again.before_removal(formats, graph, self.file, self.root, model)
                graph.model = DrawnModel(*[node for node in graph.model.nodes if node[0] != model and not node[0].startswith(model + "/")])
                again.taken_out(removed, graph)
                continue
            graph.model = model
            again.drawn_from_graph(formats, graph, [self.file])
        self.nodes_drawn = formats.nodes_drawn - self.drawn_before
        return self.drawing.read_text(encoding="utf-8")

    def both(self, *models: DrawnModel, misreads: bool = False) -> None:
        self.whole = self.drawn_after(DrawingFormats(), *models)
        self.alone = self.drawn_after(PartDrawingFormats(misreads=misreads), *models)

    with context("once a node is added under one part at its top"):
        with before.each:
            self.both(DrawnModel(("a", "Order"), ("a/x", "Total"), ("a/z", "Tax"), ("b", "Line"), ("b/y", "Price")))

        with it("should render only that part"):
            expect(self.nodes_drawn).to(equal(3))

        with it("should write the drawing a render of the whole model writes"):
            expect(self.alone).to(equal(self.whole))

    with context("once one part at its top changed, then another"):
        with before.each:
            added = DrawnModel(("a", "Order"), ("a/x", "Total"), ("a/z", "Tax"), ("b", "Line"), ("b/y", "Price"))
            self.both(added, DrawnModel(("a", "Order"), ("a/x", "Total"), ("a/z", "Tax"), ("b", "Line"), ("b/y", "Price"), ("b/w", "Weight")))

        with it("should render only each part as it changed"):
            expect(self.nodes_drawn).to(equal(6))

        with it("should write the drawing a render of the whole model writes"):
            expect(self.alone).to(equal(self.whole))

    with context("once the same part at its top changed twice"):
        with before.each:
            added = DrawnModel(("a", "Order"), ("a/x", "Total"), ("a/z", "Tax"), ("b", "Line"), ("b/y", "Price"))
            self.both(added, DrawnModel(("a", "Order"), ("a/z", "Tax"), ("b", "Line"), ("b/y", "Price")))

        with it("should write the cells a render of the whole model writes"):
            expect(sorted(DrawnIds(_DRAWIO).of(self.alone))).to(equal(sorted(DrawnIds(_DRAWIO).of(self.whole))))

        with it("should keep the cell of the node taken out, which only the drawing holds now, among the cells of its part"):
            expect(DrawnIds(_DRAWIO).of(self.alone)).to(equal(["0", "1", "n--a", "n--z", "n--x", "n--b", "n--y", "note"]))

    with context("once a node is added under one part at its top that crowds the part after it"):
        with before.each:
            self.both(DrawnModel(("a", "Order"), ("a/x", "Total"), ("a/z", "Tax"), ("a/v", "Vat"), ("a/u", "Duty"), ("a/t", "Fee"), ("b", "Line"), ("b/y", "Price")))

        with it("should render the part, then the whole model"):
            expect(self.nodes_drawn).to(equal(6 + 8))

        with it("should write the drawing a render of the whole model writes"):
            expect(self.alone).to(equal(self.whole))

    with context("once a node under one part at its top is taken off, then another added there"):
        with before.each:
            self.both("a/x", DrawnModel(("a", "Order"), ("a/z", "Tax"), ("b", "Line"), ("b/y", "Price")))

        with it("should render only the node taken off, to find its cells, then that part for the node added"):
            expect(self.nodes_drawn).to(equal(1 + 2))

        with it("should write the drawing a render of the whole model writes"):
            expect(self.alone).to(equal(self.whole))

    with context("once nodes under two parts at its top changed"):
        with before.each:
            self.both(DrawnModel(("a", "Order"), ("a/x", "Totals"), ("b", "Lines"), ("b/y", "Price")))

        with it("should render the whole model"):
            expect(self.nodes_drawn).to(equal(4))

        with it("should write the drawing a render of the whole model writes"):
            expect(self.alone).to(equal(self.whole))

    with context("once a node is added under one part at its top, which drawn alone reads back as another"):
        with before.each:
            self.both(DrawnModel(("a", "Order"), ("a/x", "Total"), ("a/z", "Tax"), ("b", "Line"), ("b/y", "Price")), misreads=True)

        with it("should render the part, then the whole model"):
            expect(self.nodes_drawn).to(equal(3 + 5))

        with it("should write the drawing a render of the whole model writes"):
            expect(self.alone).to(equal(self.whole))


class _EditsOfADrawing:
    """Edits of the model a drawing draws, each made as a node tool makes it, holding the Change Log's turn and the
    graph's reads, its drawing drawn after its answer on the thread that draws the drawings waiting (*WritesAfterAnswer*),
    which lets go of the graph while it renders the model apart from it."""

    def __init__(self, root: Path, *nodes: tuple[str, str]) -> None:
        self.root = root
        self.file, self.drawing = root / "model.md", root / "model.drawio"
        self.file.write_text("# Model\n", encoding="utf-8")
        self.formats = HeldApartFormats()
        self.texts = FileTexts()
        self.graph = EditedGraphOfModel(DrawnModel(*nodes))
        self.writes = WritesAfterAnswer(self.graph.changes)
        self._again().drawn_from_graph(self.formats, self.graph, [self.file])

    def renamed(self, was: str, now: str, *nodes: tuple[str, str]) -> None:
        """Rename the node at was to now, the graph then holding nodes, and leave its drawing to be drawn after."""
        with self._holding():
            self.writes.write_waiting_before_an_edit()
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
        self._again().drawn_from_graph(self.formats, self.graph, [self.file])

    def x_of(self, cell: str) -> str:
        """Where the drawing places cell, across."""
        text = self.text
        geometry = text.index(_ACROSS, text.index(f'id="{cell}"')) + len(_ACROSS)
        return text[geometry:text.index('"', geometry)]

    @property
    def ids_of_graph_now(self):
        """The ids the last render of the drawing gave, when the graph has changed in nothing since that render's model
        (*RendersKept* ``keys_of``)."""
        return renders_kept(self.graph).keys_of(self.drawing, _DRAWIO, [self.file], self.graph)

    def removed(self, path: str, *nodes: tuple[str, str]) -> None:
        """Remove the node at path, the graph then holding nodes, and leave its drawing to be drawn after: its own cells
        taken off, or the cells that draw it drawn again when it has none (*PersistentNode* ``write_in``)."""
        with self._holding():
            self.writes.write_waiting_before_an_edit()
            before = self._again().before_removal(self.formats, self.graph, self.file, self.root, path)
            self._logged(path, "remove", {})
            self.graph.model = DrawnModel(*nodes)
        if before.draws_its_node:
            self._drawn_after(lambda: self._again().taken_out(before.of_its_node(), self.graph))
        else:
            self._drawn_after(lambda: self._again().removed(self.formats, self.graph, [self.file], before))

    @property
    def text(self) -> str:
        return self.drawing.read_text(encoding="utf-8")

    def _drawn_after(self, draw) -> None:
        def drawn() -> None:
            with self._holding():
                draw()

        self.writes.add(lambda: None, drawn)

    def _again(self) -> DrawnAgain:
        return DrawnAgain(self.texts, self.drawing, _DRAWIO)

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
        self.edits = _EditsOfADrawing(Path(SPEC_FOLDERS.made()), ("m/order", "Order"), ("m/line", "Line"))
        self.edits.formats.hold()
        self.edits.renamed("m/order", "m/purchase", ("m/purchase", "Purchase"), ("m/line", "Line"))
        self.edits.formats.rendering.wait(5.0)

    with after.each:
        self.edits.formats.let_render()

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

    # Card 5503fe95fede: the render kept was stamped with the graph's count of changes once it was written, though it
    # drew the model as the graph held it before the edit made while it rendered.
    with context("that changes another node while the drawing renders"):
        with before.each:
            self.edits.changed(("m/purchase", "Purchase"), ("m/line", "Line"), ("m/gift", "Gift"))
            self.edits.formats.let_render()
            self.edits.writes.write_waiting()

        with it("should not take the ids its render gave as those of the graph now"):
            expect(self.edits.ids_of_graph_now).to(equal(None))


# Card 10b7e773313b: the thread drawing a rename after its answer can lose the race for the Change Log's turn to the next
# edit, so it reads the graph once that edit is taken too, and pairs the cells it kept before the rename with the model
# as two edits left it.
with description("a drawing whose rename is drawn once the next edit is taken") as self:
    with before.each:
        self.edits = _EditsOfADrawing(Path(SPEC_FOLDERS.made()), ("m/order", "Order"), ("m/line", "Line"))
        self.edits.moved("n--order", 700)
        self.edits.moved("n--line", 900)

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
