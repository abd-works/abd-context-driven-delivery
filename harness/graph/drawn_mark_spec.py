"""The mark a tool's draw carries in the file itself, so a checkout git brings a drawing, a board or a page to with no
stamps tells the tool's draw from a person's edit (cards 791212d98a69, c51ea64a8c6e, e2a3eca59432)."""

import json

from expects import equal, expect
from mamba import context, description, it

from harness.graph.drawn_mark import DrawnMark

_DRAWING = '<mxfile host="cdd">\n<diagram id="shop" name="shop"><mxGraphModel><root><mxCell id="0"/></root></mxGraphModel></diagram>\n</mxfile>\n'
_BOARD = '{\n "v": 1,\n "title": "story-map",\n "order": [\n  "epic.shop"\n ]\n}\n'
_PAGE = '<!doctype html>\n<html lang="en">\n<head><title>Cart</title></head>\n<body><p>Cart</p></body>\n</html>\n'


with description("the mark of a tool's draw"):
    with context("on a draw.io drawing"):
        with it("should hold on the text it marked"):
            expect(DrawnMark(DrawnMark(_DRAWING).marked).is_drawn_by_a_tool).to(equal(True))

        with it("should hold once git takes each line end out as two letters"):
            expect(DrawnMark(DrawnMark(_DRAWING).marked.replace("\n", "\r\n")).is_drawn_by_a_tool).to(equal(True))

        with it("should hold once an editor puts a byte-order mark first"):
            expect(DrawnMark("\ufeff" + DrawnMark(_DRAWING).marked).is_drawn_by_a_tool).to(equal(True))

        with it("should not hold once a person changed the text"):
            expect(DrawnMark(DrawnMark(_DRAWING).marked.replace('name="shop"', 'name="my shop"')).is_drawn_by_a_tool).to(equal(False))

        with it("should give back the text it marked, without the mark"):
            expect(DrawnMark(DrawnMark(_DRAWING).marked).unmarked).to(equal(_DRAWING))

    with context("on a whiteboard board"):
        with it("should hold on the text it marked"):
            expect(DrawnMark(DrawnMark(_BOARD).marked).is_drawn_by_a_tool).to(equal(True))

        with it("should hold once git takes each line end out as two letters"):
            expect(DrawnMark(DrawnMark(_BOARD).marked.replace("\n", "\r\n")).is_drawn_by_a_tool).to(equal(True))

        with it("should hold on a board saved with two-letter line ends before it was marked"):
            expect(DrawnMark(DrawnMark(_BOARD.replace("\n", "\r\n")).marked).is_drawn_by_a_tool).to(equal(True))

        with it("should not hold once a person changed the board"):
            expect(DrawnMark(DrawnMark(_BOARD).marked.replace("epic.shop", "epic.till")).is_drawn_by_a_tool).to(equal(False))

        with it("should give back the text it marked, without the mark"):
            expect(DrawnMark(DrawnMark(_BOARD).marked).unmarked).to(equal(_BOARD))

        with it("should keep the board a board"):
            expect(json.loads(DrawnMark(_BOARD).marked)["title"]).to(equal("story-map"))

    with context("on an HTML page"):
        with it("should hold on the text it marked"):
            expect(DrawnMark(DrawnMark(_PAGE).marked).is_drawn_by_a_tool).to(equal(True))

        with it("should hold once git takes each line end out as two letters"):
            expect(DrawnMark(DrawnMark(_PAGE).marked.replace("\n", "\r\n")).is_drawn_by_a_tool).to(equal(True))

        with it("should hold on a page saved with two-letter line ends before it was marked"):
            expect(DrawnMark(DrawnMark(_PAGE.replace("\n", "\r\n")).marked).is_drawn_by_a_tool).to(equal(True))

        with it("should not hold once a person changed the page"):
            expect(DrawnMark(DrawnMark(_PAGE).marked.replace("<p>Cart</p>", "<p>My cart</p>")).is_drawn_by_a_tool).to(equal(False))

        with it("should give back the text it marked, without the mark"):
            expect(DrawnMark(DrawnMark(_PAGE).marked).unmarked).to(equal(_PAGE))

        with it("should keep the doctype first, so the browser draws the page as written"):
            expect(DrawnMark(_PAGE).marked.startswith("<!doctype html>")).to(equal(True))

    # A file no board can be read from is left as it is, so the person sees what they saved.
    with context("on a whiteboard file no board can be read from"):
        with it("should take none"):
            expect(DrawnMark('{"elements": {').marked).to(equal('{"elements": {'))

    with context("on a text with no place for a mark"):
        with it("should take none"):
            expect(DrawnMark("drawn by hand").marked).to(equal("drawn by hand"))

        with it("should not hold"):
            expect(DrawnMark("drawn by hand").is_drawn_by_a_tool).to(equal(False))
