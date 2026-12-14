"""A batch of edits on a UX map kept as the knowledge graph's slice, made from a chat (``graph.batch``): the slice is
drawn from the graph once, after the last edit, as the same edits made apart leave it, and an edit that fails leaves
nothing of itself in the file (card 11111d3f4095: drawing it again for each edit took 17.6 s for fifty)."""

from functools import cache

from expects import contain, equal, expect
from mamba import before, context, description, it

import cdd_guidance.practices.ux.model.json.every_node_tool_fixture as shop
from cdd_guidance.practices.ux.model.graph_slice import UxGraphSlice
from cdd_guidance.practices.ux.model.json.every_node_tool_fixture import MAP_FILE, ShopProject


@cache
def _slice_text() -> str:
    return UxGraphSlice(shop.graph_read_from(shop.FILES)).text_of("ux.json")


def _edit(tool: str, path: str, **arguments: object) -> dict:
    return {"tool": tool, "arguments": {"file": MAP_FILE, "read_path": path, **arguments}}


_SORT = f"{shop.BROWSE}/sort-the-books"
_EDITS = [
    _edit("screen.link", shop.DETAILS, relation="showsScenarios", target=_SORT),
    _edit("screen.new_region", shop.DETAILS, name="Reviews"),
    _edit("region.new_control", f"{shop.DETAILS}/reviews", name="Rate", control_type="button"),
    _edit("control.link", f"{shop.BOOKS}/sort", relation="showsScenarios", target=_SORT),
    _edit("screen.rename", shop.LIST, name="Book Shelf"),
]


class _DrawnCounted:
    """How often a slice's lines are drawn from the graph while the block runs."""

    def __enter__(self) -> "_DrawnCounted":
        self.times, self._drawn = 0, UxGraphSlice.text_of
        UxGraphSlice.text_of = lambda slice, file: self._counted(slice, file)
        return self

    def __exit__(self, *_: object) -> None:
        UxGraphSlice.text_of = self._drawn

    def _counted(self, slice: UxGraphSlice, file: str) -> str:
        self.times += 1
        return self._drawn(slice, file)


def _project() -> ShopProject:
    return ShopProject(ux_map=_slice_text(), beside={})


with description("a batch of edits on a UX map kept as the knowledge graph's slice") as self:
    with context("each of which can be made"):
        with before.all:
            self.project = _project()
            with _DrawnCounted() as drawn:
                self.answer = self.project.batch_from_chat(_EDITS)
            self.drawn = drawn.times
            self.apart = _project()
            self.refused_apart = [self.apart.call_from_chat(each["tool"], each["arguments"]) for each in _EDITS]

        with it("should make each edit"):
            expect([each["failure"] for each in self.answer["edits"]]).to(equal([""] * len(_EDITS)))

        with it("should draw the slice once"):
            expect(self.drawn).to(equal(1))

        with it("should leave the file as the same edits made one at a time do"):
            expect((self.refused_apart, self.project.map_text)).to(equal(([""] * len(_EDITS), self.apart.map_text)))

        with it("should write the map alone, once"):
            expect(self.answer["files_written"]).to(equal([MAP_FILE]))

    with context("whose last edit cannot be made"):
        with before.all:
            self.first = _project()
            self.first.batch_from_chat(_EDITS[:1])
            self.project = _project()
            # The When is answered by two Thens, and the pair names a Then of another When.
            self.answer = self.project.batch_from_chat([_EDITS[0], _edit("screen.new_interaction", shop.DETAILS, name="Open", when=shop.OPENS, thens=[shop.SHOWN])])

        with it("should say why that one failed"):
            expect(self.answer["edits"][-1]["failure"]).to(contain("step-5"))

        with it("should leave the file holding the edits before it and nothing of it"):
            expect(self.project.map_text).to(equal(self.first.map_text))
