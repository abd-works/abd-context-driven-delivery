"""A drawing drawn again from the model the graph holds, over the drawing as it is: what it draws before an edit, kept
with the change, a rename's cells given their new ids where a person placed them, and a removal's cells taken off,
every other cell as it was (cards b14c61cd51d9, 7d52fe62717c, 6c070de9e1fc, b3e79d76700a)."""

import tempfile
from pathlib import Path

from expects import contain, equal, expect
from mamba import before, context, description, it

from harness.drawio import DrawioFile
from harness.graph.drawn_again import DrawnAgain, DrawnBefore
from harness.graph.drawn_ids import DrawnPaths
from harness.graph.file_texts import FileTexts
from harness.guidance.practice_formats import Rendered
from harness.markdown.format import Format
from harness.whiteboard import Box

_DRAWIO = Format("drawio")


class _Model:
    """A model of nodes, each its path and its label, an arrow from the first to each other."""

    def __init__(self, *nodes: tuple[str, str]) -> None:
        self.nodes = list(nodes)


class _Graph:
    """The graph a drawing is drawn from: the model it holds of the drawing's file, none when it holds none."""

    def __init__(self, model: _Model | None) -> None:
        self.model = model


class _Formats:
    """A practice's formats: each node a cell whose id is its path's last part, said to draw it (*DrawnPaths*), at the
    place its turn gives; an arrow from the first node to each other."""

    def __init__(self) -> None:
        self.renders = 0

    def drawn_for(self, format: Format, graph: _Graph, files: list[Path]) -> _Model | None:
        return graph.model

    def render(self, request) -> Rendered:
        self.renders += 1
        drawing = DrawioFile()
        page = drawing.add_page("Model", "model")
        nodes = request.drawn.nodes
        for turn, (path, label) in enumerate(nodes):
            cell = f"n--{path.rsplit('/', 1)[-1]}"
            DrawnPaths.drawn(cell, path)
            page.add(cell, label, "rounded=1;", Box(40 + 200 * turn, 40, 160, 60))
        return Rendered(request.format, drawing.save())



with description("a drawing drawn again from the model the graph holds") as self:
    with before.each:
        self.root = Path(tempfile.mkdtemp())
        self.file = self.root / "model.md"
        self.file.write_text("# Model\n", encoding="utf-8")
        self.drawing = self.root / "model.drawio"
        self.formats = _Formats()
        self.texts = FileTexts()
        self.graph = _Graph(_Model(("m/order", "Order"), ("m/line", "Line")))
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
            self.graph.model = _Model(("m/purchase", "Purchase"), ("m/line", "Line"))
            self.again.renamed(self.formats, self.graph, [self.file], self.kept, "m/purchase")
            self.text = self.drawing.read_text(encoding="utf-8")

        with it("should give the renamed node's cell its new id and name"):
            expect(self.text).to(contain('id="n--purchase"'))

        with it("should leave no cell of the old id"):
            expect('id="n--order"' in self.text).to(equal(False))

        with it("should keep the person's note"):
            expect(self.text).to(contain('id="note"'))

    with context("that removes the node at m/order"):
        with before.each:
            self.kept = self.again.before(self.formats, self.graph, self.file, self.root, "m/order").of_its_node()
            renders = self.formats.renders
            self.graph.model = _Model(("m/line", "Line"))
            self.again.taken_out(self.kept)
            self.renders_after = self.formats.renders - renders
            self.text = self.drawing.read_text(encoding="utf-8")

        with it("should take off the node's cell"):
            expect('id="n--order"' in self.text).to(equal(False))

        with it("should keep every other cell, the person's note included"):
            expect(('id="n--line"' in self.text, 'id="note"' in self.text)).to(equal((True, True)))

        with it("should render nothing after the removal"):
            expect(self.renders_after).to(equal(0))

    with context("with no model of the file on the graph"):
        with it("should draw nothing, and say so"):
            expect(DrawnAgain(self.texts, self.drawing, _DRAWIO).drawn_from_graph(self.formats, _Graph(None), [self.file])).to(equal(False))
