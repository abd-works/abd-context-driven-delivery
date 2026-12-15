"""A story moved under another epic, into one that holds none or after the stories it holds, in every format that holds
it (card 9d08cfbe8d98)."""

import json

from expects import be_empty, be_true, contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.stories.model.fixtures.edited_bookshop import BARE_STORY, EPIC, FILES, JAVASCRIPT, MAP, OTHER_STORY, PYTHON, SCENARIOS, STORY, TYPESCRIPT, WHITEBOARD, Shop
from space.session.spec_support.spec_folders import SPEC_FOLDERS

NO_STORIES = f"{EPIC}/return-books"
ONE_STORY = f"{EPIC}/check-out"
PARTED = {MAP: FILES[MAP].replace("### (S) Customer --> Add Book To Cart\n### (S) Customer --> Change Quantity\n### (S)", "### (S) Customer --> Add Book To Cart\n\n### (S) Customer --> Change Quantity\n\n### (S)")}


class Moved:
    """A Bookshop, the knowledge graph of which is read, after the node at path was moved under parent."""

    def __init__(self, path: str, parent: str, files: dict = {}, tool: str = "story.move_under") -> None:
        self.shop = Shop({**FILES, **files})
        self.shop.said_by_the_graph()
        self.answer = self.shop.answer(tool, file=MAP, read_path=path, parent={"file": MAP, "read_path": parent})
        self.failed = [failed for format in ("drawio", "claude_artifact", "python", "typescript", "javascript") if (failed := self.shop.graph.changes.failure_of(format))]
        self.said = self.shop.said_by_the_graph()
        self.read_again = Shop.read_again_from(self.shop).said_by_the_graph()

    @property
    def map(self) -> str:
        return self.shop.text(MAP)


with description("a story moved under another epic") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()

    with after.all:
        self.made.remove()

    with context("that holds no stories"):
        with before.all:
            self.moved = Moved(STORY, NO_STORIES)

        with it("should stand under that epic's heading, the stories it left listed as before"):
            expect(self.moved.map).to(contain("## (E) Fill Cart\n\n### (S) Customer --> Change Quantity\n### (S) Customer --> Empty Cart\n\n## (E) Check Out"))
            expect(self.moved.map).to(contain("## (E) Return Books\n\n### (S) Customer --> Add Book To Cart\n"))

        with it("should take its story tests and its scenarios to the folder its new path names, their text as it was"):
            for file in (PYTHON, TYPESCRIPT, JAVASCRIPT):
                expect([self.moved.shop.text(file), self.moved.shop.text(file.replace("fill-cart", "return-books"))]).to(equal(["", FILES[file]]))
            expect(self.moved.shop.text(SCENARIOS)).not_to(contain("Add Book To Cart"))
            expect(self.moved.shop.text(f"story_tests/{NO_STORIES}/add-book-to-cart/add_book_to_cart_story.test.md")).to(contain("## Story: Add Book To Cart", "| Tiny Tales | 5 | a card |", "*Then* the Cart total is <total>"))

        with it("should be drawn there"):
            expect(self.moved.failed).to(be_empty)
            drawn = {shape["text"].rpartition("\n")[2]: shape for shape in json.loads(self.moved.shop.text(WHITEBOARD))["elements"].values()}
            story, epic = drawn["Add Book To Cart"], drawn["Return Books"]
            expect(epic["x"] <= story["x"] < story["x"] + story["w"] <= epic["x"] + epic["w"]).to(be_true)

        with it("should be on the graph as a fresh read of the files gives it"):
            expect(self.moved.said).to(equal(self.moved.read_again))

    with context("that holds one"):
        with before.all:
            self.moved = Moved(OTHER_STORY, ONE_STORY)

        with it("should stand last there, in the list its stories stand in"):
            expect(self.moved.map).to(contain("## (E) Check Out\n\n### (S) Customer --> Pay For Cart\n### (S) Customer --> Change Quantity\n\n## (E) Return Books"))

        with it("should be on the graph as a fresh read of the files gives it"):
            expect(self.moved.said).to(equal(self.moved.read_again))

    with context("from a map that parts its stories by a blank line"):
        with before.all:
            self.moved = Moved(OTHER_STORY, ONE_STORY, PARTED)

        with it("should be parted so there too"):
            expect(self.moved.map).to(contain("### (S) Customer --> Pay For Cart\n\n### (S) Customer --> Change Quantity\n\n## (E) Return Books"))

    with context("that holds it already"):
        with before.all:
            self.moved = Moved(STORY, f"{EPIC}/fill-cart")

        with it("should stand last there, its story tests and scenarios where they were"):
            expect(self.moved.map).to(contain("### (S) Customer --> Change Quantity\n### (S) Customer --> Empty Cart\n### (S) Customer --> Add Book To Cart\n\n## (E) Check Out"))
            expect([self.moved.shop.text(PYTHON), self.moved.shop.text(SCENARIOS)]).to(equal([FILES[PYTHON], FILES[SCENARIOS]]))

    with context("at the top of the map, beside its sub-epics"):
        with before.all:
            self.moved = Moved(BARE_STORY, EPIC)

        with it("should stand last there, one level higher"):
            expect(self.moved.map).to(contain("## (E) Return Books\n## (S) Customer --> Empty Cart"))
            expect(self.moved.said).to(equal(self.moved.read_again))


with description("the last sub-epic of a story map, moved under the one above it") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()
        self.moved = Moved(NO_STORIES, ONE_STORY, {MAP: f"{FILES[MAP].rstrip()}\n\nBack in a month.\n\n## Questions\n\n* Who pays?\n"}, "epic.move_under")

    with after.all:
        self.made.remove()

    with it("should stay where it is written, one level lower, with a section after the map where it was"):
        expect(self.moved.map).to(contain("## (E) Check Out\n\n### (S) Customer --> Pay For Cart\n\n### (E) Return Books\n\nBack in a month.\n\n## Questions\n\n* Who pays?\n"))

    with it("should be on the graph as a fresh read of the files gives it"):
        expect(self.moved.said).to(equal(self.moved.read_again))
