"""A batch of edits on a UX map kept as the knowledge graph's slice, made from a chat (``graph.batch``): the slice is
drawn from the graph once, after the last edit, as the same edits made apart leave it, and an edit that fails leaves
nothing of itself in the file (card 11111d3f4095: drawing it again for each edit took 17.6 s for fifty)."""

import json
from collections import Counter
from contextlib import contextmanager
from functools import cache
from pathlib import Path
from typing import Any, Callable, Iterator

from expects import be_empty, contain, equal, expect
from mamba import before, context, description, it

import cdd_guidance.practices.ux.model.json.every_node_tool_fixture as shop
from cdd_guidance.practices.ux.model.graph_slice import UxGraphSlice
from cdd_guidance.practices.stories.model.story_folders import StoryFolders
from cdd_guidance.practices.ux.model.json.every_node_tool_fixture import MAP_FILE, ShopProject
from harness.graph.graph_manifest import FileKey
from harness.graph.graph_reads import GraphReads


@cache
def _slice_text() -> str:
    return UxGraphSlice(shop.graph_read_from(shop.FILES)).text_of(shop.MAP_FILE)


def _edit(tool: str, path: str, **arguments: object) -> dict:
    return {"tool": tool, "arguments": {"file": MAP_FILE, "read_path": path, **arguments}}


_SORT = f"{shop.BROWSE}/sort-the-books"
_EDITS = [
    _edit("screen.link", shop.DETAILS, relation="shows_scenarios", target=_SORT),
    _edit("screen.new_region", shop.DETAILS, name="Reviews"),
    _edit("region.new_control", f"{shop.DETAILS}/reviews", name="Rate", control_type="button"),
    _edit("control.link", f"{shop.BOOKS}/sort", relation="shows_scenarios", target=_SORT),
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


@contextmanager
def _counted(kind: type, operation: str, named: Callable[[Any], str]) -> Iterator[Counter]:
    """How often operation of kind runs while the block runs, by the name named gives what it runs on."""
    times, run = Counter(), getattr(kind, operation)

    def counted(this: Any, *given: Any) -> Any:
        times[named(given[0] if given else this)] += 1
        return run(this, *given)

    setattr(kind, operation, counted)
    try:
        yield times
    finally:
        setattr(kind, operation, run)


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

    # Seven edits of the Guidance page took 14 s: before each, 69 files were hashed 10,795 times in all and the folder
    # of each story was listed again for every scenario linked to it (card 33c0429ed024).
    with context("each of a screen that links a story and its scenarios, whose files the graph holds as they are"):
        with before.all:
            self.project = _project()
            self.project.batch_from_chat([_edit("screen.edit_field", shop.LIST, field="state", text='{"page": "first"}')])
            edits = [_edit("screen.edit_field", shop.LIST, field="state", text=json.dumps({"page": page})) for page in ("second", "third")]
            with _counted(FileKey, "keeps_as_is", lambda path: Path(path).name) as self.compared, _counted(StoryFolders, "files_of", str) as self.listed, _counted(GraphReads, "open_path", str) as self.looked_up:
                self.answer = self.project.batch_from_chat(edits)

        with it("should make each edit"):
            expect([each["failure"] for each in self.answer["edits"]]).to(equal(["", ""]))

        with it("should compare no file with what the graph read, as an edit that finds its node is refused nothing"):
            expect(self.compared).to(be_empty)

        # Card 4a59321f0013: a look-up of the screen while the graph holds what it held at the last reads nothing again.
        with it("should ask for the story's files at most once each time the screen is looked up, however many of its scenarios are linked"):
            expect((list(self.listed), self.listed[shop.BROWSE])).to(equal(([shop.BROWSE], min(self.listed[shop.BROWSE], self.looked_up["ux"]))))

    with context("that names a screen the map holds nowhere"):
        with before.all:
            self.project = _project()
            with _counted(FileKey, "keeps_as_is", lambda path: Path(path).name) as self.compared, _counted(GraphReads, "open_path", str) as self.waited:
                self.answer = self.project.batch_from_chat([_edit("screen.rename", "shop/book-shelf", name="Shelf")])

        with it("should refuse it, naming the screens the map holds"):
            expect(self.answer["edits"][0]["failure"]).to(contain(shop.LIST))

        with it("should refuse it before it waits for the graph's reads"):
            expect(self.waited).to(be_empty)

        with it("should compare each file with what the graph read once"):
            expect({file: times for file, times in self.compared.items() if times > 1}).to(be_empty)

    with context("that names a screen the map holds nowhere, the map changed by hand since the graph read it"):
        with before.all:
            self.project = _project()
            map_file = self.project.root / MAP_FILE
            map_file.write_text(map_file.read_text(encoding="utf-8").replace("Cart opens", "The cart opens"), encoding="utf-8")
            with _counted(GraphReads, "open_path", str) as self.waited:
                self.project.batch_from_chat([_edit("screen.rename", "shop/book-shelf", name="Shelf")])

        with it("should wait for the graph's reads before it answers"):
            expect(self.waited).to(equal({"ux": 1}))
