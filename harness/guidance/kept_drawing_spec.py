"""What a person drew on a render's cells stays joined to them when the render names its cells anew: a shape in a lane, an
edge between cards, words on an arrow. kept_document_spec.py says which cells and elements stay at all."""
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from expects import equal, expect
from mamba import before, context, description, it

from harness.guidance.kept_document import KeptDocument
from harness.markdown.format import Format

# Ids as the draw.io editor gives them to what a person draws.
SHAPE, GROUP, IN_GROUP, EDGE, SECOND_EDGE, WORDS = (f"Vd8pLq2RkW0sTz_xYb1C-{number}" for number in range(1, 7))
# As long as an id of the editor's, and a hyphen and a number after it, but a render's own words.
LOOKS_LIKE_THE_EDITORS = "an-old-render-s-line-7"


def _vertex(cell_id: str, words: str, box: tuple, parent: str = "1") -> str:
    x, y, width, height = box
    return f'<mxCell id="{cell_id}" value="{words}" vertex="1" parent="{parent}"><mxGeometry x="{x}" y="{y}" width="{width}" height="{height}" as="geometry" /></mxCell>'


def _edge(cell_id: str, source: str, target: str, parent: str = "1", style: str = "", bends: str = "") -> str:
    return f'<mxCell id="{cell_id}" style="endArrow=classic;{style}" edge="1" parent="{parent}" source="{source}" target="{target}"><mxGeometry relative="1" as="geometry">{bends}</mxGeometry></mxCell>'


def _page(*cells: str) -> str:
    return f'<mxfile><diagram name="Model" id="model"><mxGraphModel><root><mxCell id="0" /><mxCell id="1" parent="0" />{"".join(cells)}</root></mxGraphModel></diagram></mxfile>'


# What an earlier render drew: a lane, a card and a lane with no words in it, and a lane and a card with none on the page.
EARLIER = (
    _vertex("old-lane", "Shop", (100, 100, 600, 400)),
    _vertex("old-card", "Cart", (20, 60, 120, 60), "old-lane"),
    _vertex("inner-lane", "", (300, 100, 250, 200), "old-lane"),
    _vertex("outer-lane", "", (800, 100, 300, 300)),
    _vertex("gone-card", "", (500, 600, 100, 50)),
)
# The render now: the lane lower and to the left, the card in it, and neither of the others.
NOW = _page(_vertex("new-lane", "Shop", (40, 300, 600, 400)), _vertex("new-card", "Cart", (20, 60, 120, 60), "new-lane"))


class Kept:
    """What a person drew on EARLIER, kept on NOW."""

    def __init__(self, *own: str) -> None:
        self.kept = KeptDocument(Format("drawio")).onto(_page(*EARLIER, *own), NOW)
        self.cells = {cell.get("id"): cell for cell in ET.fromstring(self.kept.text).iter("mxCell")}

    def joined(self, cell_id: str) -> tuple:
        """The container, the source and the target the cell names."""
        return tuple(self.cells[cell_id].get(end) for end in ("parent", "source", "target"))

    def place(self, cell_id: str) -> tuple:
        """The container the cell is in, and where in it and how large it is."""
        geometry = self.cells[cell_id].find("mxGeometry")
        return (self.cells[cell_id].get("parent"), *(float(geometry.get(side) or 0) for side in ("x", "y", "width", "height")))

    def points(self, cell_id: str) -> list:
        """Each point the edge's geometry writes, by what it is."""
        return [(point.get("as"), float(point.get("x")), float(point.get("y"))) for point in self.cells[cell_id].find("mxGeometry").iter("mxPoint")]

    @property
    def names_nothing_there(self) -> list:
        """Each cell that names a container or an end the file does not hold."""
        return [cell_id for cell_id in self.cells if any(named is not None and named not in self.cells for named in self.joined(cell_id))]


with description("what a person drew on a render's cells, kept when the render names its cells anew") as self:
    with before.all:
        self.in_lane = Kept(_vertex(SHAPE, "", (50, 200, 90, 40), "old-lane"), _vertex(GROUP, "", (200, 250, 150, 100), "old-lane"), _vertex(IN_GROUP, "Mine", (10, 15, 60, 30), GROUP))
        self.lane_gone = Kept(_vertex(SHAPE, "", (20, 30, 90, 40), "inner-lane"), _vertex(GROUP, "", (20, 30, 90, 40), "outer-lane"))
        bend = '<Array as="points"><mxPoint x="250" y="500" /></Array>'
        self.joined = Kept(
            _edge(EDGE, "old-card", "gone-card", "old-lane", bends=bend),
            _edge(SECOND_EDGE, "gone-card", "old-card", style="exitX=1;exitY=0.5;exitDx=0;exitDy=0;"),
            f'<mxCell id="{WORDS}" value="pays" vertex="1" connectable="0" parent="{EDGE}"><mxGeometry x="-0.2" relative="1" as="geometry"><mxPoint as="offset" /></mxGeometry></mxCell>',
        )
        # An arrow of the earlier render's, 100 long, between two cards beside each other.
        self.arrow_gone = Kept(
            _vertex("left-card", "", (100, 700, 100, 50)), _vertex("right-card", "", (300, 700, 100, 50)), _edge("24", "left-card", "right-card"),
            f'<mxCell id="{WORDS}" value="pays" vertex="1" connectable="0" parent="24"><mxGeometry x="0.5" relative="1" as="geometry"><mxPoint x="-10" y="-20" as="offset" /></mxGeometry></mxCell>',
        )

    with it("should name no parent, source or target that is not in the file, in any of these"):
        expect([kept.names_nothing_there for kept in (self.in_lane, self.lane_gone, self.joined, self.arrow_gone)]).to(equal([[]] * 4))

    with it("should leave out a render's arrow whose id only looks like one the editor gives"):
        expect(LOOKS_LIKE_THE_EDITORS in Kept(_edge(LOOKS_LIKE_THE_EDITORS, "old-card", "gone-card")).cells).to(equal(False))

    with context("with a shape and a group of shapes in a lane that is drawn again somewhere else"):
        with it("should put the shape and the group in the new lane, where the person sees them"):
            expect((self.in_lane.place(SHAPE), self.in_lane.place(GROUP))).to(equal((("new-lane", 110, 0, 90, 40), ("new-lane", 260, 50, 150, 100))))

        with it("should keep the group's shapes in it, as they were"):
            expect(self.in_lane.place(IN_GROUP)).to(equal((GROUP, 10, 15, 60, 30)))

    with context("with a shape in a lane that is gone, in one lane that is drawn again and in none"):
        with it("should put it in the nearest container drawn again, or on the page, where the person sees it"):
            expect((self.lane_gone.place(SHAPE), self.lane_gone.place(GROUP))).to(equal((("new-lane", 380, -70, 90, 40), ("1", 820, 130, 90, 40))))

    with context("with an edge from a card drawn again to one that is gone, words of its own on it"):
        with it("should join the edge to the card drawn again"):
            expect((self.joined.joined(EDGE), self.joined.joined(SECOND_EDGE))).to(equal((("new-lane", "new-card", None), ("1", None, "new-card"))))

        with it("should end the edge where it ended on the card that is gone"):
            expect((self.joined.points(EDGE)[-1], self.joined.points(SECOND_EDGE))).to(equal((("targetPoint", 460, 318.75), [("sourcePoint", 600, 625)])))

        with it("should keep its bends where the person sees them, and its words on it"):
            expect((self.joined.points(EDGE)[0], self.joined.cells[WORDS].get("parent"), self.joined.cells[WORDS].find("mxGeometry").get("relative"))).to(equal(((None, 310, 300), EDGE, "1")))

    with context("with an arrow of an earlier render's, no words on it, between two cards the render has no say over"):
        # Card 1d425694db9c: actions-model.drawio lost the 11 arrows to a base of another module each time it was drawn
        # again, since the render drew fewer than half of the page's cards and so was taken to name every cell anew.
        with before.all:
            others = [_vertex(name, name, (0, place * 100, 90, 40)) for place, name in enumerate(("Base", "Kind", "Other kind"))]
            self.beside = Kept(*others, _edge("24", "Kind", "Base"), _edge("25", "Kind", "gone-card"))

        with it("should keep the arrow between them"):
            expect(self.beside.joined("24")).to(equal(("1", "Kind", "Base")))

        with it("should leave out the one to a card that is gone"):
            expect("25" in self.beside.cells).to(equal(False))

    with context("with a person's words on a render's arrow that is left out"):
        with it("should keep the words where the arrow had them"):
            expect((self.arrow_gone.place(WORDS), self.arrow_gone.cells[WORDS].find("mxGeometry").get("relative"), self.arrow_gone.points(WORDS))).to(equal((("1", 265, 705, 0, 0), None, [])))

    with context("on a whiteboard, with a person's arrow on a card drawn again and one on a card that is gone"):
        with before.all:
            note = {"type": "note", "text": "Ask Ann", "x": 5, "y": 6, "w": 7, "h": 8}
            held = {
                "class.0aedc74188": {"type": "shape", "text": "Cart", "x": 20, "y": 40, "w": 120, "h": 60},
                "class.5b3c9e1a20": {"type": "shape", "text": "", "x": 220, "y": 40, "w": 120, "h": 60},
                "ann": note,
                "mine-1": {"type": "arrow", "from": "class.0aedc74188", "to": "ann"},
                # A bar too wide for one element, drawn in two pieces, which the render draws in one.
                "epic.5b3c9e1a21": {"type": "shape", "text": "Sell Books", "x": 20, "y": 0, "w": 2000, "h": 30},
                "epic.5b3c9e1a21~2": {"type": "shape", "text": "", "x": 2020, "y": 0, "w": 2000, "h": 30},
                "mine-3": {"type": "arrow", "from": "ann", "to": "epic.5b3c9e1a21~2"},
                "mine-2": {"type": "arrow", "from": "ann", "to": "class.5b3c9e1a20", "label": "asks"},
            }
            now = {"class.f271c07704": {"type": "shape", "text": "Cart", "x": 60, "y": 40, "w": 120, "h": 60}, "epic.5b3c9e1a21": held["epic.5b3c9e1a21"]}
            self.board = KeptDocument(Format("claude_artifact")).onto(*(json.dumps({"order": list(elements), "elements": elements}) for elements in (held, now)))
            self.elements = json.loads(self.board.text)["elements"]

        with it("should join the arrow to the card drawn again"):
            expect((self.elements["mine-1"], self.elements["mine-3"])).to(equal(({"type": "arrow", "from": "class.f271c07704", "to": "ann"}, {"type": "arrow", "from": "ann", "to": "epic.5b3c9e1a21"})))

        with it("should leave out and name the arrow that has nothing to join"):
            expect(("mine-2" in self.elements, "mine-2 'asks', an arrow on class.5b3c9e1a20, which is gone" in self.board.dropped)).to(equal((False, True)))
