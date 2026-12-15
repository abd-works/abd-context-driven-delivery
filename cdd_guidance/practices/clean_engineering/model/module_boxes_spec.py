"""Where the boxes of a modules drawing stand once a module went under another (card 92a30153e17a)."""

from expects import equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.clean_engineering.model.module_boxes import BoxesOnDrawing, ModuleBoxes
from harness.graph.drawn_ids import DrawnKeys
from harness.whiteboard import Box

# A module's box by its path, and the module drawn round it.
_Placed = dict[str, tuple[Box, str]]


def _drawio(boxes: _Placed) -> str:
    """A draw.io drawing of boxes, each measured there from the corner of the one round it."""
    cells = []
    for path, (box, parent) in boxes.items():
        corner = boxes[parent][0] if parent else Box(0, 0, 0, 0)
        cells.append(f'<mxCell id="{path}" value="{path}" vertex="1" parent="{parent or 1}"><mxGeometry x="{box.x - corner.x:g}" y="{box.y - corner.y:g}" width="{box.w:g}" height="{box.h:g}" as="geometry" /></mxCell>')
    return f'<root><mxCell id="1" parent="0" />{"".join(cells)}</root>'


def _placed(before: _Placed, after: _Placed, moved: str) -> dict[str, Box]:
    """Where each module's box stands after moved went to its path, drawn before the move as before and after it as after;
    each box of before is named by the path its module has now."""
    was, now = _drawio(before), _drawio(after)
    text = ModuleBoxes(BoxesOnDrawing.of(was), _keys(before), BoxesOnDrawing.of(now), _keys(after)).placed(moved)
    return {path: BoxesOnDrawing.of(text).box(path) for path in after}


def _keys(boxes: _Placed) -> DrawnKeys:
    return DrawnKeys(tuple(boxes), {path: (path, "") for path in boxes})


_DESK, _TILL = Box(40, 100, 280, 100), Box(40, 232, 280, 100)
_FAR = Box(40, 900, 280, 100)


with description("the boxes of a drawing after a module went under another"):
    with context("that held none, with a module below it"):
        with before.all:
            self.boxes = _placed({"desk": (_DESK, ""), "till": (_TILL, ""), "desk/ledger": (_FAR, "")}, {"desk": (Box(40, 100, 312, 200), ""), "till": (_TILL, ""), "desk/ledger": (_FAR, "desk")}, "desk/ledger")

        with it("stand the module at the foot of the one it went under"):
            expect(self.boxes["desk/ledger"]).to(equal(Box(56, 188, 280, 100)))

        with it("stand the one below as far below as it was"):
            expect(self.boxes["till"]).to(equal(Box(40, 332, 280, 100)))

    with context("that has room beside a module it held"):
        with before.all:
            held, beside = (Box(40, 100, 700, 220), ""), (Box(56, 200, 280, 100), "desk")
            self.boxes = _placed({"desk": held, "desk/notes": beside, "desk/ledger": (_FAR, "")}, {"desk": held, "desk/notes": beside, "desk/ledger": (_FAR, "desk")}, "desk/ledger")

        with it("stand the module there"):
            expect(self.boxes["desk/ledger"]).to(equal(Box(348, 200, 280, 100)))

        with it("keep the one it went under as large as it was"):
            expect(self.boxes["desk"]).to(equal(Box(40, 100, 700, 220)))

    with context("that has no room for it"):
        with before.all:
            held, beside = (Box(40, 100, 312, 220), ""), (Box(56, 200, 280, 100), "desk")
            self.boxes = _placed({"desk": held, "desk/notes": beside, "desk/ledger": (_FAR, "")}, {"desk": held, "desk/notes": beside, "desk/ledger": (_FAR, "desk")}, "desk/ledger")

        with it("stand the module below those it held"):
            expect(self.boxes["desk/ledger"]).to(equal(Box(56, 312, 280, 100)))

        with it("grow the one it went under to hold it"):
            expect(self.boxes["desk"]).to(equal(Box(40, 100, 312, 324)))

    with context("that is in another one, with a module below and one right of it"):
        with before.all:
            outer = (Box(40, 100, 660, 300), "")
            others = {"shop/till": (Box(56, 290, 280, 100), "shop"), "shop/till/drawer": (Box(60, 300, 100, 50), "shop/till"), "shop/stock": (Box(400, 180, 280, 100), "shop")}
            self.boxes = _placed(
                {"shop": outer, "shop/desk": (Box(56, 180, 280, 100), "shop"), **others, "shop/desk/ledger": (_FAR, "")},
                {"shop": outer, "shop/desk": (Box(56, 180, 360, 200), "shop"), **others, "shop/desk/ledger": (_FAR, "shop/desk")},
                "shop/desk/ledger",
            )

        with it("shift the one below down, with the modules in it"):
            expect((self.boxes["shop/till"], self.boxes["shop/till/drawer"])).to(equal((Box(56, 390, 280, 100), Box(60, 400, 100, 50))))

        with it("shift the one right of it to the right"):
            expect(self.boxes["shop/stock"]).to(equal(Box(480, 180, 280, 100)))

        with it("grow the one round them all"):
            expect(self.boxes["shop"]).to(equal(Box(40, 100, 736, 402)))

    with context("to the top of the project, over another"):
        with before.all:
            self.boxes = _placed({"desk": (_DESK, ""), "ledger": (_DESK, "desk")}, {"desk": (_DESK, ""), "ledger": (_DESK, "")}, "ledger")

        with it("stand it below the others"):
            expect(self.boxes["ledger"]).to(equal(Box(40, 232, 280, 100)))
