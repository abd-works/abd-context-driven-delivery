"""The ids a render gives a drawing's cells or a board's elements: read from a render, paired between a render of the
model before a rename and one after it, given to the drawing's own cells, and taken off it for a node removed, every
other line of the drawing as it was (card b14c61cd51d9)."""

import json

from expects import equal, expect
from mamba import context, description, it

from harness.graph.drawn_ids import DrawnIds
from harness.markdown.format import Format

# Seed: a class diagram as its render draws it, Order's card holding a cell inside it, an arrow from Order to Line,
# and a note a person drew.
_DRAWING = (
    '<mxfile>\n'
    '  <mxCell id="0" />\n'
    '  <mxCell id="1" parent="0" />\n'
    '  <UserObject label="Order" id="m--order">\n'
    '    <mxCell vertex="1" parent="1"><mxGeometry x="40" y="60" as="geometry" /></mxCell>\n'
    '  </UserObject>\n'
    '  <mxCell id="m--order/total" value="total" vertex="1" parent="m--order" />\n'
    '  <mxCell id="m--line" value="Line" vertex="1" parent="1" />\n'
    '  <mxCell id="m--order-to-m--line" edge="1" source="m--order" target="m--line" parent="1" />\n'
    '  <mxCell id="note" value="ask Pat" vertex="1" parent="1" />\n'
    '</mxfile>\n'
)
_RENAMED = _DRAWING.replace('label="Order"', 'label="Purchase"').replace("m--order", "m--purchase")


def _board(*elements: tuple[str, dict]) -> str:
    return json.dumps({"title": "Shop", "order": [key for key, _ in elements], "elements": dict(elements), "versions": {key: 1 for key, _ in elements}})


_BOARD = _board(
    ("card.order", {"type": "shape", "text": "Order", "x": 40, "y": 60}),
    ("card.line", {"type": "shape", "text": "Line", "x": 300, "y": 60}),
    ("arrow.order-line", {"type": "arrow", "from": "card.order", "to": "card.line"}),
    ("note", {"type": "text", "text": "ask Pat", "x": 0, "y": 400}),
)


with description("the ids a render gives a drawing's cells"):
    with context("of a draw.io drawing"):
        with it("should read each cell's id in the order the drawing writes them"):
            expect(DrawnIds(Format("drawio")).of(_DRAWING)).to(equal(["0", "1", "m--order", "m--order/total", "m--line", "m--order-to-m--line", "note"]))

        with context("rendered before a rename and after it"):
            with it("should pair each id the render gave before with the one it gives after, where they differ"):
                ids = DrawnIds(Format("drawio"))
                expect(ids.paired(ids.of(_DRAWING), ids.of(_RENAMED))).to(equal({"m--order": "m--purchase", "m--order/total": "m--purchase/total", "m--order-to-m--line": "m--purchase-to-m--line"}))

            with it("should give the drawing's cells their new ids, with every cell and arrow that names one, the rest as it was"):
                keys = {"m--order": "m--purchase", "m--order/total": "m--purchase/total", "m--order-to-m--line": "m--purchase-to-m--line"}
                expect(DrawnIds(Format("drawio")).rekeyed(_DRAWING, keys)).to(equal(_DRAWING.replace("m--order", "m--purchase")))

        with context("of a node removed"):
            with it("should take off its cells, each cell inside one and each arrow that joins one, every other line as it was"):
                left = DrawnIds(Format("drawio")).taken_out(_DRAWING, {"m--order", "m--order/total", "m--order-to-m--line"})
                expect(left).to(equal("".join(line for line in _DRAWING.splitlines(keepends=True) if "m--order" not in line and "mxGeometry" not in line and "</UserObject>" not in line)))

            with it("should leave a drawing that draws none of them as it was"):
                expect(DrawnIds(Format("drawio")).taken_out(_DRAWING, {"m--gone"})).to(equal(_DRAWING))

    with context("of a whiteboard"):
        with it("should read each element's key in the board's order"):
            expect(DrawnIds(Format("whiteboard")).of(_BOARD)).to(equal(["card.order", "card.line", "arrow.order-line", "note"]))

        with it("should give the board's elements their new keys, with each arrow's ends, its order and its versions"):
            rekeyed = json.loads(DrawnIds(Format("whiteboard")).rekeyed(_BOARD, {"card.order": "card.purchase"}))
            expect((rekeyed["order"], rekeyed["elements"]["arrow.order-line"]["from"], sorted(rekeyed["versions"]), rekeyed["elements"]["card.purchase"]["x"])).to(equal((
                ["card.purchase", "card.line", "arrow.order-line", "note"], "card.purchase", ["arrow.order-line", "card.line", "card.purchase", "note"], 40,
            )))

        with it("should take off a node's elements and each arrow that joins one, every other element as it was"):
            left = json.loads(DrawnIds(Format("whiteboard")).taken_out(_BOARD, {"card.order"}))
            expect((list(left["elements"]), left["order"])).to(equal((["card.line", "note"], ["card.line", "note"])))
