"""The drawings of a domain model after each edit of one of its events: in draw.io and on a whiteboard they show what a
drawing of the document as it now is shows, and no box of the event as it was (card 593fe059c14b). Each edit is made on
a graph that read the document and as the first call of a server that only opened its names."""

import json
import re

from expects import be_empty, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.clean_engineering.model.edited_project_spec_support import projects_closed
from cdd_guidance.practices.ddd.model.domain_on_graph import BOOKSHOP, CONTEXT_FILES, DOCUMENT
from cdd_guidance.practices.ddd.model.drawio.drawio_bounded_context_map import DrawIOBoundedContextMap
from cdd_guidance.practices.ddd.model.markdown.nodes import MarkdownBoundedContextMap
from cdd_guidance.practices.ddd.model.served_domain_spec_support import DrawnBoxes, ServedDomain
from cdd_guidance.practices.ddd.model.whiteboard.whiteboard_bounded_context_map import WhiteboardBoundedContextMap

_DRAWN = {DOCUMENT.replace(".md", ".drawio"): DrawIOBoundedContextMap, DOCUMENT.replace(".md", ".whiteboard"): WhiteboardBoundedContextMap}
_EVENT = "ordering/order/order-placed"
_EDITS = {
    "a new event": ("ordering/order", "aggregate.new_domain_event", {"name": "OrderPaid", "payload": ["total: Money"]}),
    "renamed": (_EVENT, "domain-event.rename", {"name": "OrderSubmitted"}),
    "removed": (_EVENT, "domain-event.remove", {}),
    "carrying another payload": (_EVENT, "domain-event.set_payload", {"payload": ["orderId: OrderId", "total: Money"]}),
    "reacted to by another": (_EVENT, "domain-event.link", {"relation": "consumers", "target": "catalogue/book"}),
    "reacted to by nobody": (_EVENT, "domain-event.unlink", {"relation": "consumers", "target": "ordering/basket"}),
    "published by another": (_EVENT, "domain-event.move_under", {"parent": "catalogue/book"}),
}


def _drawn(text: str) -> dict[str, str]:
    """The drawings of the document text, by their paths."""
    return {file: kind().render(MarkdownBoundedContextMap().parse(text)) for file, kind in _DRAWN.items()}


_SHOP = {DOCUMENT: BOOKSHOP, **CONTEXT_FILES, **_drawn(BOOKSHOP)}


class _Edited:
    """What the drawings of the bookshop show once each edit is made, where that is not what they are to show."""

    def __init__(self, is_read: bool) -> None:
        self.unlike = []
        for said, (path, tool, arguments) in _EDITS.items():
            shop = ServedDomain(_SHOP, formats=("markdown", "drawio", "claude_artifact"), is_read=is_read)
            shop.edited(path, tool, **arguments)
            texts = shop.texts
            for file, expected in _drawn(texts[DOCUMENT]).items():
                shown, to_show = DrawnBoxes(texts[file]).words, DrawnBoxes(expected).words
                if shown != to_show or texts[file] == _SHOP[file] and said != "reacted to by nobody":
                    self.unlike.append((said, file, sorted(set(shown) ^ set(to_show))))


_NOTE = "Ana: ask Ben"


def _by_hand(text: str) -> str:
    """The drawing text once a person moved the box of OrderPlaced and drew a note."""
    x, y = DrawnBoxes(text).place_of("OrderPlaced")
    if text.lstrip().startswith("<"):
        geometry = re.compile(r'<mxGeometry x="([^"]*)" y="([^"]*)"')
        boxes = (geometry.search(text, named.start()) for named in re.finditer("OrderPlaced", text))
        box = next(each for each in boxes if each is not None and (float(each[1]), float(each[2])) == (x, y))
        return f'{text[:box.start()]}<mxGeometry x="{x + 7}" y="{y + 11}"{text[box.end():]}'.replace("</root>", f'<mxCell id="ana" value="{_NOTE}" style="shape=note;" vertex="1" parent="1"><mxGeometry x="900" y="20" width="120" height="60" as="geometry"/></mxCell></root>', 1)
    board = json.loads(text)
    box = next(each for each in board["elements"].values() if (each.get("x"), each.get("y")) == (x, y) and "OrderPlaced" in (each.get("text") or ""))
    box["x"], box["y"] = x + 7, y + 11
    board["elements"]["ana"] = {"type": "sticky", "color": "red", "text": _NOTE, "x": 2000, "y": 20, "w": 200, "h": 100}
    board["order"].append("ana")
    return json.dumps(board)


class _DrawnByHand:
    """The drawings a person moved the event's box in and drew a note on, rendered with that, once the event is renamed."""

    def __init__(self) -> None:
        hand = {file: _by_hand(text) for file, text in _drawn(BOOKSHOP).items()}
        shop = ServedDomain({**_SHOP, **hand}, formats=("markdown", "drawio", "claude_artifact"))
        for format in ("drawio", "claude_artifact"):
            shop.call("render.render", guidance=["ddd-model"], format=format, paths=[DOCUMENT])
        shop.edited(_EVENT, "domain-event.rename", name="OrderSubmitted")
        self.kept = {file: (DrawnBoxes(text).place_of("OrderSubmitted"), _NOTE in DrawnBoxes(text).words) for file, text in shop.texts.items() if file in _DRAWN}
        self.drawn_by_hand = {file: (DrawnBoxes(text).place_of("OrderPlaced"), True) for file, text in hand.items()}


with description("the drawings of a domain model") as self:
    with before.all:
        self.read, self.opened, self.by_hand = _Edited(is_read=True), _Edited(is_read=False), _DrawnByHand()

    with after.all:
        projects_closed()

    with context("whose event is edited"):
        with it("should show what the document then says, and nothing it no longer says"):
            expect(self.read.unlike).to(be_empty)

        with it("should show it after the first call of a new server"):
            expect(self.opened.unlike).to(be_empty)

        with it("should keep the event's box where a person moved it, and the note they drew"):
            expect(self.by_hand.kept).to(equal(self.by_hand.drawn_by_hand))
