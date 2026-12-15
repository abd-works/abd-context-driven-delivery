"""What a person changed on a drawing by hand, put onto the drawing a tool draws next (*DrawingMerge*, card 8821c7a75dd6)."""

import json
import re

from expects import be_empty, contain, equal, expect, raise_error
from mamba import before, context, description, it

from harness.graph.drawing_content import DrawingUnreadable
from harness.graph.drawing_merge import DrawingMerge, Merged
from harness.markdown.format import Format

_NONE: dict[str, str] = {}


def _page(*cells: str, name: str = "Map") -> str:
    return f'<mxfile><diagram id="p" name="{name}"><mxGraphModel><root><mxCell id="0"/><mxCell id="1" parent="0"/>{"".join(cells)}</root></mxGraphModel></diagram></mxfile>'


def _card(cell: str, words: str, style: str = "rounded=1;fillColor=#fff;", x: int = 10) -> str:
    return f'<mxCell id="{cell}" value="{words}" style="{style}" vertex="1" parent="1"><mxGeometry x="{x}" y="20" width="100" height="40" as="geometry"/></mxCell>'


def _arrow(cell: str, source: str, target: str, style: str = "endArrow=block;entryX=0;") -> str:
    return f'<mxCell id="{cell}" value="" style="{style}" edge="1" parent="1" source="{source}" target="{target}"><mxGeometry relative="1" as="geometry"/></mxCell>'


def _board(**elements: dict) -> str:
    return json.dumps({"v": 1, "title": "map", "order": list(elements), "elements": elements}, indent=1)


def _note(words: str, **fields: object) -> dict:
    return {"type": "shape", "text": words, "x": 10, "y": 20, "w": 100, "h": 40, "color": "yellow", **fields}


def _drawn(last: str, by_hand: str, rendered: str, format: str = "drawio", ids: dict[str, str] = _NONE) -> Merged:
    """The drawing a person saved as by_hand, a tool having drawn it as last, once the tool draws rendered."""
    return DrawingMerge(Format(format), last, by_hand).onto(rendered, ids)


def _words_in(text: str) -> dict[str, str]:
    return dict(re.findall(r'<mxCell id="([^"]+)" value="([^"]*)"', text))


_BROWSE, _BUY = _card("browse", "Browse Books"), _card("buy", "Buy Book", x=200)
_LAST = _page(_BROWSE, _BUY, _arrow("next", "browse", "buy"))


with description("a draw.io drawing a person changed by hand"):
    with context("whose box they gave a colour, then the story it draws renamed"):
        with before.all:
            by_hand = _LAST.replace(_BROWSE, _card("browse", "Browse Books", "rounded=1;fillColor=#f00;strokeWidth=3;"))
            rendered = _page(_card("search", "Search Books"), _BUY, _arrow("next", "search", "buy"))
            self.drawn = _drawn(_LAST, by_hand, rendered, ids={"browse": "search"})

        with it("should show the new name in the person's colour, with nothing told"):
            expect(self.drawn.text).to(contain('id="search" value="Search Books" style="rounded=1;fillColor=#f00;strokeWidth=3;"'))
            expect(self.drawn.told).to(be_empty)

    with context("whose box they gave other words"):
        with before.all:
            self.by_hand = _LAST.replace("Browse Books", "Look at Books")

        with it("should keep those words when the model says what it said, with nothing told"):
            drawn = _drawn(_LAST, self.by_hand, _page(_BROWSE, _card("buy", "Pay for Book", x=200)))
            expect((_words_in(drawn.text), drawn.told)).to(equal(({"browse": "Look at Books", "buy": "Pay for Book"}, ())))

        with it("should keep them when the model says others too, telling both once"):
            drawn = _drawn(_LAST, self.by_hand, _page(_card("browse", "Search Books"), _BUY))
            expect((_words_in(drawn.text)["browse"], len(drawn.told))).to(equal(("Look at Books", 1)))
            expect(drawn.told[0]).to(contain("Look at Books", "Search Books", "browse"))

        with it("should tell nothing when the model says the person's words now"):
            drawn = _drawn(_LAST, self.by_hand, _page(_card("browse", "Look at Books"), _BUY))
            expect((_words_in(drawn.text)["browse"], drawn.told)).to(equal(("Look at Books", ())))

        with it("should tell them when the model draws the box no more"):
            drawn = _drawn(_LAST, self.by_hand, _page(_BUY))
            expect(drawn.told[0]).to(contain("Look at Books"))

    with context("whose box says several members, one of which they gave other words"):
        with before.all:
            self.box = "&lt;b&gt;Cart&lt;/b&gt;&lt;hr/&gt;open()&lt;br/&gt;pay()&lt;br/&gt;"
            self.last = _page(_card("cart", self.box))
            self.by_hand = self.last.replace("open()", "open it()")

        with it("should keep them beside a member the model added and one it renamed"):
            drawn = _drawn(self.last, self.by_hand, self.last.replace("open()&lt;br/&gt;pay()", "open()&lt;br/&gt;total()&lt;br/&gt;settle()"))
            expect((_words_in(drawn.text)["cart"], drawn.told)).to(equal((self.box.replace("open()", "open it()&lt;br/&gt;total()").replace("pay()", "settle()"), ())))

        with it("should tell only that member's words when the model renamed it too"):
            drawn = _drawn(self.last, self.by_hand, self.last.replace("open()", "unlock()"))
            expect(drawn.told).to(equal(("'open it()' (cart) stays as a person wrote it there; the model now says 'unlock()'.",)))

    with context("whose box they took off"):
        with before.all:
            self.by_hand = _page(_BUY)

        with it("should leave it off, with an arrow drawn to it since, and tell nothing"):
            drawn = _drawn(_LAST, self.by_hand, _page(_BROWSE, _card("buy", "Pay for Book", x=200), _arrow("next", "browse", "buy"), _arrow("new", "buy", "browse")))
            expect((_words_in(drawn.text), drawn.told)).to(equal(({"buy": "Pay for Book"}, ())))

        with it("should leave it off when the model says others words in it, and tell them"):
            drawn = _drawn(_LAST, self.by_hand, _page(_card("browse", "Search Books"), _BUY))
            expect((_words_in(drawn.text), len(drawn.told))).to(equal(({"buy": "Buy Book"}, 1)))
            expect(drawn.told[0]).to(contain("Search Books"))

    with context("whose arrow they led to another box"):
        with before.all:
            last = _page(_BROWSE, _BUY, _card("read", "Read Book", x=400), _arrow("next", "browse", "buy"))
            by_hand = last.replace(_arrow("next", "browse", "buy"), _arrow("next", "browse", "read", "endArrow=block;entryX=1;"))
            self.drawn = _drawn(last, by_hand, last.replace("Buy Book", "Pay for Book"))

        with it("should leave it there, joined where the person joined it"):
            expect(self.drawn.text).to(contain('style="endArrow=block;entryX=1;" edge="1" parent="1" source="browse" target="read"'))

    with context("whose box they moved, and drew one of their own beside"):
        with before.all:
            self.by_hand = _page(_card("browse", "Browse Books", x=70), _BUY, _arrow("next", "browse", "buy"), _card("mine", "Ask Ann"))
            self.merge = DrawingMerge(Format("drawio"), _LAST, self.by_hand)

        with it("should be drawn over as it is, since a place and a box of their own are kept by every draw"):
            expect(self.merge.as_last_drawn).to(equal(self.by_hand))
            expect(self.merge.onto("what is drawn", {})).to(equal(Merged("what is drawn")))

    with context("in words, colours and boxes taken off at once"):
        with before.all:
            by_hand = _page(_card("browse", "Look at Books", "rounded=1;fillColor=#f00;", x=70), _card("mine", "Ask Ann"))
            self.cells = _words_in(DrawingMerge(Format("drawio"), _LAST, by_hand).as_last_drawn)
            self.text = DrawingMerge(Format("drawio"), _LAST, by_hand).as_last_drawn

        with it("should be drawn over as a tool last drew it, at the person's places, with the box of their own"):
            expect(self.cells).to(equal({"browse": "Browse Books", "mine": "Ask Ann", "buy": "Buy Book", "next": ""}))
            expect((self.text.count('x="70"'), self.text.count("#f00"))).to(equal((1, 0)))

    with context("that cannot be read, or whose pages the editor packed"):
        with it("should be refused, since what it holds is not known"):
            for text in ("<mxfile><diag", '<mxfile><diagram id="p" name="Map">7VhNc5swEP01</diagram></mxfile>'):
                expect(lambda: DrawingMerge(Format("drawio"), _LAST, text)).to(raise_error(DrawingUnreadable))


with description("a whiteboard a person changed by hand"):
    with before.all:
        self.last = _board(browse=_note("Browse Books"), buy=_note("Buy Book", x=200), next={"type": "arrow", "from": "browse", "to": "buy"})

    with it("should keep their words, colour and box taken off, and take what the model changed beside them"):
        by_hand = _board(browse=_note("Look at Books", color="red"), mine=_note("Ask Ann"))
        drawn = _drawn(self.last, by_hand, self.last.replace("Buy Book", "Pay for Book").replace('"yellow"', '"green"', 1), "claude_artifact")
        shown = json.loads(drawn.text)
        expect((shown["elements"]["browse"]["text"], shown["elements"]["browse"]["color"], shown["order"])).to(equal(("Look at Books", "red", ["browse"])))
        expect(len(drawn.told)).to(equal(2))

    with it("should be drawn over as a tool last drew it, at the person's places"):
        by_hand = _board(browse=_note("Look at Books", x=70), mine=_note("Ask Ann"))
        shown = json.loads(DrawingMerge(Format("claude_artifact"), self.last, by_hand).as_last_drawn)["elements"]
        expect({name: (each.get("text"), each.get("x")) for name, each in shown.items()}).to(equal({"browse": ("Browse Books", 70), "mine": ("Ask Ann", 10), "buy": ("Buy Book", 200), "next": (None, None)}))
