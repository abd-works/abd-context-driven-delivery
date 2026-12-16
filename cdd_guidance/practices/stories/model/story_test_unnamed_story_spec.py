"""A notes edit of a story whose story test names it by its block alone, with no comment line that says `Story:` above
it, as 167 of this repository's 269 story tests in code are written: the edit writes that line with the notes under it,
as a story test written from its scenarios file names its story, and answers within its time target, where it was
left waiting in the change log and took 7 to 8 seconds (card 9d08cfbe8d98)."""

import time

from expects import be_below, contain, equal, expect
from mamba import after, before, description, it

from cdd_guidance.practices.stories.model.fixtures.edited_bookshop import EDIT_TARGET_SECONDS, FILES, MAP, PYTHON, STORY, Shop
from space.session.spec_support.spec_folders import SPEC_FOLDERS

UNNAMED = {**FILES, PYTHON: FILES[PYTHON].replace("# Story: Add Book To Cart\n# Actor: Customer\n", "")}

with description("a story whose story test names it by its block alone") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()
        self.shop = Shop(UNNAMED, chosen=(("acceptance_tests", "python"),))
        self.shop.call("story-map.show", file=MAP)
        started = time.perf_counter()
        self.shop.call("story.edit_field", file=MAP, read_path=STORY, field="notes", text="A Customer may buy ten.")
        self.took = time.perf_counter() - started
        self.python = self.shop.text(PYTHON)
        self.waiting = self.shop.call("graph.synch")

    with after.all:
        self.made.remove()

    with it("should have its notes written under a comment line naming it, just above its block"):
        above_block = self.python.split('with story("Add Book To Cart"):')[0]
        expect(above_block.split("\n\n# Story: Add Book To Cart\n# Actor: Customer\n")[-1]).to(contain("# | A Customer may buy ten.\n"))

    with it("should leave nothing waiting to be written"):
        expect(self.waiting["waiting"]).to(equal([]))

    with it("should answer within its time target"):
        expect(self.took).to(be_below(EDIT_TARGET_SECONDS))
