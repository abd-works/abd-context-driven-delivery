"""The ids a render gives a drawing's cells or a board's elements: read from a render, keyed by the paths of the nodes
each draws, paired by that key between a render of the model before a rename and one after it, given to the drawing's
own cells, and taken off it for a node removed, every other line of the drawing as it was (cards b14c61cd51d9,
7d52fe62717c)."""

import json

from expects import equal, expect, have_key
from mamba import before, context, description, it

from harness.graph.drawn_ids import DrawnIds, DrawnKeys, DrawnPaths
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
# What the adapter said each cell of the two renders draws: Order at m/order, renamed m/purchase, Line at m/line, and
# the arrow between them; the cell inside Order's card, the page's own cells and the note it said nothing of.
_SAID = {"m--order": ("m/order", ""), "m--line": ("m/line", ""), "m--order-to-m--line": ("m/order", "m/line", "association")}
_SAID_RENAMED = {"m--purchase": ("m/purchase", ""), "m--line": ("m/line", ""), "m--purchase-to-m--line": ("m/purchase", "m/line", "association")}


def _keyed(text: str, said: dict) -> DrawnKeys:
    """text's ids keyed as an adapter said it drew them, while a render gathered them (*DrawnPaths*)."""
    with DrawnPaths.gathering() as gathered:
        for cell, key in said.items():
            DrawnPaths.drawn(cell, *key[:-1], part=key[-1])
    return DrawnIds(Format("drawio")).keyed(text, gathered)


def _paired(before: str, said: dict, after: str, said_after: dict) -> dict:
    """The pairing of a render before Order's rename to Purchase with one after it."""
    return DrawnIds(Format("drawio")).paired(_keyed(before, said).renamed("m/order", "m/purchase"), _keyed(after, said_after))


def _board(*elements: tuple[str, dict]) -> str:
    return json.dumps({"title": "Shop", "order": [key for key, _ in elements], "elements": dict(elements), "versions": {key: 1 for key, _ in elements}})


_BOARD = _board(
    ("card.order", {"type": "shape", "text": "Order", "x": 40, "y": 60}),
    ("card.line", {"type": "shape", "text": "Line", "x": 300, "y": 60}),
    ("arrow.order-line", {"type": "arrow", "from": "card.order", "to": "card.line"}),
    ("note", {"type": "text", "text": "ask Pat", "x": 0, "y": 400}),
)

# Seed: a story map with three epics at its top, Plan, Ship and Learn, each drawn from its own cell, and a legend a
# person drew; and Ship drawn alone with a story added.
_MAP = (
    '<mxfile>\n'
    '  <mxCell id="0" />\n'
    '  <mxCell id="1" parent="0" />\n'
    '  <mxCell id="plan" value="Plan" vertex="1" parent="1"><mxGeometry x="0" width="100" as="geometry" /></mxCell>\n'
    '  <mxCell id="plan/draft" value="Draft" vertex="1" parent="1"><mxGeometry x="0" width="50" as="geometry" /></mxCell>\n'
    '  <mxCell id="ship" value="Ship" vertex="1" parent="1"><mxGeometry x="200" width="100" as="geometry" /></mxCell>\n'
    '  <mxCell id="ship/pack" value="Pack" vertex="1" parent="1"><mxGeometry x="200" width="50" as="geometry" /></mxCell>\n'
    '  <mxCell id="learn" value="Learn" vertex="1" parent="1"><mxGeometry x="400" width="100" as="geometry" /></mxCell>\n'
    '  <mxCell id="legend" value="Key" vertex="1" parent="1"><mxGeometry x="210" width="50" as="geometry" /></mxCell>\n'
    '</mxfile>\n'
)
_SHIP_ALONE = (
    '<mxfile>\n'
    '  <mxCell id="0" />\n'
    '  <mxCell id="1" parent="0" />\n'
    '  <mxCell id="ship" value="Ship" vertex="1" parent="1"><mxGeometry x="200" width="150" as="geometry" /></mxCell>\n'
    '  <mxCell id="ship/pack" value="Pack" vertex="1" parent="1"><mxGeometry x="200" width="50" as="geometry" /></mxCell>\n'
    '  <mxCell id="ship/label" value="Label" vertex="1" parent="1"><mxGeometry x="260" width="50" as="geometry" /></mxCell>\n'
    '</mxfile>\n'
)
_TOPS = ["plan", "ship", "learn"]
_MAP_BOARD = _board(
    ("epic.plan", {"type": "shape", "text": "Plan", "x": 0, "y": 0, "w": 100}),
    ("story.user.draft", {"type": "shape", "text": "Draft", "x": 0, "y": 200, "w": 50}),
    ("epic.ship", {"type": "shape", "text": "Ship", "x": 200, "y": 0, "w": 100}),
    ("subepic.0.pack", {"type": "shape", "text": "Pack", "x": 200, "y": 100, "w": 100}),
    ("epic.learn", {"type": "shape", "text": "Learn", "x": 400, "y": 0, "w": 100}),
)


with description("the ids a render gives a drawing's cells"):
    with context("of a draw.io drawing"):
        with it("should read each cell's id in the order the drawing writes them"):
            expect(DrawnIds(Format("drawio")).of(_DRAWING)).to(equal(["0", "1", "m--order", "m--order/total", "m--line", "m--order-to-m--line", "note"]))

        with it("should key a cell drawn inside a cell the adapter keyed by that cell's key and its turn inside it"):
            expect(_keyed(_DRAWING, _SAID).keys["m--order/total"]).to(equal(("m/order", "/1")))

        with context("rendered before a rename and after it"):
            with it("should pair each cell with the one drawn for the same nodes, the renamed node's path as it is now"):
                expect(_paired(_DRAWING, _SAID, _RENAMED, _SAID_RENAMED)).to(equal({"m--order": "m--purchase", "m--order/total": "m--purchase/total", "m--order-to-m--line": "m--purchase-to-m--line"}))

            with it("should pair them though the render after draws a cell more, which no place in the order pairs"):
                more = _RENAMED.replace('  <mxCell id="note"', '  <mxCell id="m--purchase-badge" value="new" vertex="1" parent="1" />\n  <mxCell id="note"')
                said = {**_SAID_RENAMED, "m--purchase-badge": ("m/purchase", "badge")}
                expect(_paired(_DRAWING, _SAID, more, said)).to(equal({"m--order": "m--purchase", "m--order/total": "m--purchase/total", "m--order-to-m--line": "m--purchase-to-m--line"}))

            with it("should pair them though the render after writes its cells in another order"):
                line = '  <mxCell id="m--line" value="Line" vertex="1" parent="1" />\n'
                reordered = _RENAMED.replace(line, "").replace('  <UserObject label="Purchase"', line + '  <UserObject label="Purchase"')
                expect(_paired(_DRAWING, _SAID, reordered, _SAID_RENAMED)).to(equal({"m--order": "m--purchase", "m--order/total": "m--purchase/total", "m--order-to-m--line": "m--purchase-to-m--line"}))

            # Card de297ab137fd: a thin slice's epic header drawn before headers said their epic was refused, and every
            # synch failed on the rename of that epic.
            with context("whose render before drew a cell for no node that the render after no longer draws"):
                with it("should not pair it with any cell"):
                    unsaid = {cell: key for cell, key in _SAID.items() if cell != "m--line"}
                    gone = _RENAMED.replace('  <mxCell id="m--line" value="Line" vertex="1" parent="1" />\n', "")
                    expect(_paired(_DRAWING.replace('"m--line"', '"m--line-old"'), unsaid, gone, _SAID_RENAMED)).not_to(have_key("m--line-old"))

                with it("should name it to be taken off the drawing"):
                    unsaid = {cell: key for cell, key in _SAID.items() if cell != "m--line"}
                    gone = _RENAMED.replace('  <mxCell id="m--line" value="Line" vertex="1" parent="1" />\n', "")
                    before = _keyed(_DRAWING.replace('"m--line"', '"m--line-old"'), unsaid).renamed("m/order", "m/purchase")
                    expect(DrawnIds(Format("drawio")).unpaired(before, _keyed(gone, _SAID_RENAMED))).to(equal(["m--line-old"]))

            # Card 5db4edae90fe: a region moved to another screen left the lines its controls had drawn in the first.
            with context("whose render before drew more cells for a node than the render after"):
                with it("should name each cell the render after no longer draws to be taken off the drawing"):
                    fewer = _RENAMED.replace('  <mxCell id="m--line" value="Line" vertex="1" parent="1" />\n', "")
                    expect(DrawnIds(Format("drawio")).unpaired(_keyed(_DRAWING, _SAID).renamed("m/order", "m/purchase"), _keyed(fewer, _SAID_RENAMED))).to(equal(["m--line"]))

            with it("should give the drawing's cells their new ids, with every cell and arrow that names one, the rest as it was"):
                keys = {"m--order": "m--purchase", "m--order/total": "m--purchase/total", "m--order-to-m--line": "m--purchase-to-m--line"}
                expect(DrawnIds(Format("drawio")).rekeyed(_DRAWING, keys)).to(equal(_DRAWING.replace("m--order", "m--purchase")))

            with it("should leave an attribute of no cell that equals an id as it was"):
                paged = _DRAWING.replace("<mxfile>", '<mxfile>\n  <diagram id="m--order" name="Order">').replace("</mxfile>", "  </diagram>\n</mxfile>")
                rekeyed = DrawnIds(Format("drawio")).rekeyed(paged, {"m--order": "m--purchase"})
                expect('<diagram id="m--order" name="Order">' in rekeyed).to(equal(True))

            # Card c682c9808a5b: a story card wrapped to carry its link to the story map's heading was drawn whole on
            # every rename, 0.5 s on this repository's story map, since only its words could be written alone.
            with context("whose renamed node's cells are written alone"):
                with it("should give a cell wrapped to carry a link the words and the link the render writes on it, its place as it was"):
                    linked = _DRAWING.replace('label="Order"', 'label="Order" link="map.md#order"')
                    rendered = _RENAMED.replace('label="Purchase"', 'label="Purchase" link="map.md#purchase"')
                    ids = DrawnIds(Format("drawio"))
                    said = ids.said_on(rendered, ["m--purchase"])
                    expect(ids.cells_renamed(linked, {"m--order": "m--purchase"}, said)).to(equal(linked.replace('label="Order" link="map.md#order"', 'label="Purchase" link="map.md#purchase"').replace('="m--order"', '="m--purchase"')))

                with it("should give a cell written on its own the words the render writes on it"):
                    ids = DrawnIds(Format("drawio"))
                    said = ids.said_on(_DRAWING.replace('value="Line"', 'value="Item"'), ["m--line"])
                    expect(ids.cells_renamed(_DRAWING, {}, said)).to(equal(_DRAWING.replace('value="Line"', 'value="Item"')))

            # Card 37dc7b374712: a rename drawn onto the drawing as it is finds a renamed node's cell by the id the
            # drawing still gives it under the old name.
            with context("that is drawn onto the drawing as it is"):
                with it("should say, while it is drawn, the id the drawing gives the cell drawn for the renamed node"):
                    with DrawnPaths.held(_keyed(_DRAWING, _SAID).renamed("m/order", "m/purchase")):
                        expect(DrawnPaths.held_id("m/purchase")).to(equal("m--order"))

                with it("should say no id once it is drawn"):
                    with DrawnPaths.held(_keyed(_DRAWING, _SAID).renamed("m/order", "m/purchase")):
                        pass
                    expect(DrawnPaths.held_id("m/purchase")).to(equal(None))

                with it("should say no id for a cell the drawing does not draw"):
                    with DrawnPaths.held(_keyed(_DRAWING, _SAID).renamed("m/order", "m/purchase")):
                        expect(DrawnPaths.held_id("m/purchase", part="badge")).to(equal(None))

        with context("of a node removed"):
            with it("should keep only the cells drawn for the node or a node under it, the arrow that joins it to another included"):
                expect(_keyed(_DRAWING, _SAID).under("m/order").ids).to(equal(("m--order", "m--order/total", "m--order-to-m--line")))

            with it("should keep no cell drawn for no node, which a person may have drawn"):
                expect("note" in _keyed(_DRAWING, _SAID).under("m").ids).to(equal(False))

            with it("should take off its cells, each cell inside one and each arrow that joins one, every other line as it was"):
                left = DrawnIds(Format("drawio")).taken_out(_DRAWING, {"m--order", "m--order/total", "m--order-to-m--line"})
                expect(left).to(equal("".join(line for line in _DRAWING.splitlines(keepends=True) if "m--order" not in line and "mxGeometry" not in line and "</UserObject>" not in line)))

            with it("should leave a drawing that draws none of them as it was"):
                expect(DrawnIds(Format("drawio")).taken_out(_DRAWING, {"m--gone"})).to(equal(_DRAWING))

        with context("of a story map, each part at its top drawn from its own cell"):
            with it("should find the cells drawn for one part at the top, and those of the parts before and after it"):
                found = DrawnIds(Format("drawio")).of_top_part(_MAP, "ship", _TOPS)
                expect((found.own, found.left, found.right)).to(equal((("ship", "ship/pack"), ("plan", "plan/draft"), ("learn",))))

            with it("should find none for a part whose first cell is not the cell of a part at the top"):
                expect(DrawnIds(Format("drawio")).of_top_part(_MAP, "legend", _TOPS)).to(equal(None))

            with it("should put the part drawn alone in where its cells were, every other line as it was"):
                written = DrawnIds(Format("drawio")).replaced(_MAP, ("ship", "ship/pack"), _SHIP_ALONE)
                expect(DrawnIds(Format("drawio")).of(written)).to(equal(["0", "1", "plan", "plan/draft", "ship", "ship/pack", "ship/label", "learn", "legend"]))

            with it("should hold the part drawn alone, standing clear of the parts beside it, to stand clear"):
                beside = DrawnIds(Format("drawio")).of_top_part(_MAP, "ship", _TOPS)
                expect(DrawnIds(Format("drawio")).stands_clear(_MAP, _SHIP_ALONE, beside)).to(equal(True))

            with it("should hold the part drawn alone, crowding the cells of the part after it, not to stand clear"):
                beside = DrawnIds(Format("drawio")).of_top_part(_MAP, "ship", _TOPS)
                crowding = _SHIP_ALONE.replace('x="260" width="50"', 'x="380" width="50"')
                expect(DrawnIds(Format("drawio")).stands_clear(_MAP, crowding, beside)).to(equal(False))

    with context("of a whiteboard"):
        with it("should read each element's key in the board's order"):
            expect(DrawnIds(Format("claude_artifact")).of(_BOARD)).to(equal(["card.order", "card.line", "arrow.order-line", "note"]))

        with it("should give the board's elements their new keys, with each arrow's ends, its order and its versions"):
            rekeyed = json.loads(DrawnIds(Format("claude_artifact")).rekeyed(_BOARD, {"card.order": "card.purchase"}))
            expect((rekeyed["order"], rekeyed["elements"]["arrow.order-line"]["from"], sorted(rekeyed["versions"]), rekeyed["elements"]["card.purchase"]["x"])).to(equal((
                ["card.purchase", "card.line", "arrow.order-line", "note"], "card.purchase", ["arrow.order-line", "card.line", "card.purchase", "note"], 40,
            )))

        with it("should take off a node's elements and each arrow that joins one, every other element as it was"):
            left = json.loads(DrawnIds(Format("claude_artifact")).taken_out(_BOARD, {"card.order"}))
            expect((list(left["elements"]), left["order"])).to(equal((["card.line", "note"], ["card.line", "note"])))

    with context("of a story map's board, each part at its top drawn from its own element"):
        with it("should find the elements drawn for one part at the top, from its own to the next of its role"):
            found = DrawnIds(Format("claude_artifact")).of_top_part(_MAP_BOARD, "epic.ship", _TOPS)
            expect((found.own, found.left, found.right)).to(equal((("epic.ship", "subepic.0.pack"), ("epic.plan", "story.user.draft"), ("epic.learn",))))

        with it("should find none for a part whose first element the board does not hold"):
            expect(DrawnIds(Format("claude_artifact")).of_top_part(_MAP_BOARD, "epic.gone", _TOPS)).to(equal(None))

        with context("that keeps at its back a screen card drawn under a story of the part, which reading passes over"):
            with before.each:
                self.board = json.loads(_MAP_BOARD)
                self.board["order"].append("screen.packed")
                self.board["elements"]["screen.packed"] = {"type": "shape", "text": "Packing page", "x": 210, "y": 300, "w": 50}
                self.board = json.dumps(self.board)
                self.alone = _board(("epic.ship", {"type": "shape", "text": "Ship", "x": 200, "y": 0, "w": 150}), ("subepic.0.pack", {"type": "shape", "text": "Pack", "x": 200, "y": 100, "w": 100}))

            with it("should hold the part drawn alone to stand clear of the parts beside it that reading finds"):
                beside = DrawnIds(Format("claude_artifact")).of_top_part(self.board, "epic.ship", _TOPS)
                expect(DrawnIds(Format("claude_artifact")).stands_clear(self.board, self.alone, beside, lambda cell: not cell.startswith("screen."))).to(equal(True))

        with it("should put the part drawn alone in where its elements were, in the board's order"):
            alone = _board(("epic.ship", {"type": "shape", "text": "Ship", "x": 200, "y": 0, "w": 150}), ("story.user.label", {"type": "shape", "text": "Label", "x": 260, "y": 200, "w": 50}))
            written = json.loads(DrawnIds(Format("claude_artifact")).replaced(_MAP_BOARD, ("epic.ship", "subepic.0.pack"), alone))
            expect(written["order"]).to(equal(["epic.plan", "story.user.draft", "epic.ship", "story.user.label", "epic.learn"]))
