"""A removal written in a drawing from what its change keeps, the node already off the graph: the cells drawn for the
node and the nodes under it taken off, every other cell as it was; a drawing that drew none of them passes, and any
format but a drawing is not written here (cards 598d3cd7d4cb, 6c070de9e1fc, b3e79d76700a)."""

from pathlib import Path

from expects import equal, expect
from mamba import after, before, context, description, it

from harness.graph.change_log import NodeChange
from harness.graph.drawn_ids import DrawnKeys
from harness.graph.drawn_again import DrawnBefore
from harness.graph.removal_places import RemovalPlaces
from harness.graph.removal_written import RemovalWritten
from harness.graph.render_stamps import RenderStamps
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_DRAWING = (
    '<mxfile><diagram id="model" name="Model"><mxGraphModel><root>\n'
    '<mxCell id="0" />\n'
    '<mxCell id="1" parent="0" />\n'
    '<mxCell id="n--order" value="Order" vertex="1" parent="1"><mxGeometry x="40" y="40" width="160" height="60" as="geometry" /></mxCell>\n'
    '<mxCell id="n--order/total" value="total" vertex="1" parent="n--order"><mxGeometry x="10" y="30" width="60" height="20" as="geometry" /></mxCell>\n'
    '<mxCell id="n--line" value="Line" vertex="1" parent="1"><mxGeometry x="240" y="40" width="160" height="60" as="geometry" /></mxCell>\n'
    '<mxCell id="note" value="ask Pat" vertex="1" parent="1"><mxGeometry x="900" y="40" width="80" height="40" as="geometry" /></mxCell>\n'
    '</root></mxGraphModel></diagram></mxfile>\n'
)
# What the render before the removal of m/order drew: Order, the total drawn inside it, and Line.
_DRAWN = DrawnKeys(("n--order", "n--order/total", "n--line"), {"n--order": ("m/order", ""), "n--order/total": ("m/order", "/1"), "n--line": ("m/line", "")})


def _removal(drawings: dict) -> NodeChange:
    """The removal of the node at m/order, keeping what each drawing drew."""
    return NodeChange("Model", "m/order", "model.md", "remove", written_at=RemovalPlaces(drawings=drawings))


with description("a removal written in a drawing from what its change keeps") as self:
    with before.each:
        self.made = SPEC_FOLDERS.since()
        self.root = Path(SPEC_FOLDERS.made())
        (self.root / "model.drawio").write_text(_DRAWING, encoding="utf-8")
        self.stamps = RenderStamps()
        self.kept = DrawnBefore("model.drawio", "model.md", _DRAWN, "m/order").said()

    with after.each:
        made = getattr(self, "made", None)
        if made is not None:
            made.remove()

    with context("whose change kept what the drawing drew"):
        with before.each:
            self.written = RemovalWritten(self.stamps, self.root, _removal({"drawio": self.kept})).written_in("drawio")
            self.text = (self.root / "model.drawio").read_text(encoding="utf-8")

        with it("should say it wrote the removal"):
            expect(self.written).to(equal(True))

        with it("should take off the cells drawn for the node, the one drawn inside it included"):
            expect(('id="n--order"' in self.text, 'id="n--order/total"' in self.text)).to(equal((False, False)))

        with it("should keep every other cell, the person's note included"):
            expect(('id="n--line"' in self.text, 'id="note"' in self.text)).to(equal((True, True)))

    with context("whose change kept nothing of the drawing, as one drawn beside no file of the node"):
        with it("should pass, writing nothing"):
            written = RemovalWritten(self.stamps, self.root, _removal({})).written_in("drawio")
            expect((written, (self.root / "model.drawio").read_text(encoding="utf-8"))).to(equal((True, _DRAWING)))

    with context("kept before cells were keyed by path"):
        with it("should take nothing off, since it cannot tell the node's cells from a person's"):
            unkeyed = {"drawing": "model.drawio", "file": "model.md", "path": "m/order", "ids": ["n--order", "n--line", "note"]}
            RemovalWritten(self.stamps, self.root, _removal({"drawio": unkeyed})).written_in("drawio")
            expect((self.root / "model.drawio").read_text(encoding="utf-8")).to(equal(_DRAWING))

    with context("in a format that is not a drawing"):
        with it("should not write it here"):
            expect(RemovalWritten(self.stamps, self.root, _removal({"drawio": self.kept})).written_in("markdown")).to(equal(False))
